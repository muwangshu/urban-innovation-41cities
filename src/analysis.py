"""Section 3.3. Common support, counterfactual comparisons and average linkage."""

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage
from scipy.sparse import csr_matrix
from scipy.special import ndtr
from threadpoolctl import threadpool_limits

from .posterior import Design, Posterior
from .inputs import STAGES, LANDS, METRICS, PAIRS, ranks, write

# Retain the original random streams and precision for the reported intervals.
EXTENDED = {("far", "S", "R"), ("metro", "R", "A")}
SINGLE_PRECISION = {("dist", "S", "R"), ("dist", "S", "A"), ("dist", "R", "A")}


def pair_sample(candidate, left, right):
    exclusive = candidate[candidate[left].ne(candidate[right])]
    group = exclusive.groupby("cell")[left]
    left_count = group.transform("sum")
    right_count = group.transform("size") - left_count
    return exclusive[left_count.ge(3) & right_count.ge(3)]


def difference(left, right, draws, single_precision=False):
    beta, sigma2, _ = draws
    out = np.empty(len(beta), dtype=np.float32 if single_precision else np.float64)
    for start in range(0, len(beta), 256):
        batch = slice(start, start + 256)
        coeff = (beta[batch] / np.sqrt(1 + sigma2[batch, None])).T
        a, b = left @ coeff, right @ coeff
        ndtr(a, out=a)
        ndtr(b, out=b)
        if single_precision:
            # Legacy storage: float32 differences with float64 block averaging.
            out[batch] = (100 * (a - b)).astype(np.float32).mean(axis=0, dtype=float)
        else:
            out[batch] = 100 * (a - b).mean(axis=0)
    return out


def compare_metric(df, key, index, quick, prepared=False):
    scores = df["z_" + key] if prepared else ranks(df, key, normal=True)
    valid = scores.notna() & df.log_area.notna() & df.land.isin(LANDS)
    candidate = df[valid & df[list(STAGES)].any(axis=1)]
    samples = {(a, b): pair_sample(candidate, a, b) for a, b in PAIRS}
    cells = set().union(*(q.cell.unique() for q in samples.values()))
    if any(q.empty for q in samples.values()):
        raise ValueError(f"{key}: at least one stage pair lacks common support.")
    # Every valid hotspot in the union of eligible cells is used for estimation.
    fit = candidate[candidate.cell.isin(cells)]
    design = Design(fit)
    posterior = Posterior(design.matrix(fit), scores.loc[fit.index].to_numpy(), design)
    seed = 342117 if key == "dist" else 251119 + index * 100
    rng = np.random.default_rng(seed)
    base_draws = 32768 if key == "dist" else 65536
    if quick:
        base_draws = 1024
    draws = posterior.sample(base_draws, rng)
    results, supports = [], []
    for (a, b), q in samples.items():
        light = (key, a, b) in SINGLE_PRECISION
        label = a + "-" + b
        left = csr_matrix(design.matrix(q.assign(**{a: 1, b: 0})))
        right = csr_matrix(design.matrix(q.assign(**{a: 0, b: 1})))
        values = difference(left, right, draws, light)
        if (key, a, b) in EXTENDED:
            extra = [
                difference(left, right, posterior.sample(512 if quick else 32768, rng))
                for _ in range(6)
            ]
            values = np.concatenate([values, *extra])
        lo, median, hi = np.quantile(values, [0.025, 0.5, 0.975])
        results.append(
            {
                "metric": key,
                "pair": label,
                "left": a,
                "right": b,
                "n_cities": q.city.nunique(),
                "n_cells": q.cell.nunique(),
                "n_blocks": len(q),
                "n_left": int(q[a].sum()),
                "n_right": int(q[b].sum()),
                "median": median,
                "lo": lo,
                "hi": hi,
                "draws": len(values),
            }
        )
        by_cell = q.groupby(["city", "land"])[[a, b]].sum().reset_index()
        by_cell.columns = ["city", "land", "n_left", "n_right"]
        by_cell.insert(0, "pair", label)
        by_cell.insert(0, "metric", key)
        supports.append(by_cell)
    fit_info = {
        "metric": key,
        "n_blocks": len(fit),
        "n_cities": fit.city.nunique(),
        "n_cells": len(cells),
        "parameters": len(design.names),
        "nodes": len(posterior.grid),
        "seed": seed,
        "tau_mean": float(posterior.weights @ posterior.grid),
        "base_draws": base_draws,
    }
    return results, supports, fit_info


def cluster(contrasts):
    """RMSD computed from unrounded medians. Condensed-vector order is K,S,R,A."""
    pairs = [a + "-" + b for a, b in PAIRS]
    grid = contrasts.pivot(index="pair", columns="metric", values="median").loc[
        pairs, list(METRICS)
    ]
    if len(contrasts) != 36 or not np.isfinite(grid.to_numpy()).all():
        raise ValueError("All six metrics and six pairs are required.")
    d = np.sqrt((grid**2).mean(axis=1))
    tree = linkage(d.to_numpy(), method="average")
    branches = dict(enumerate(STAGES))
    merges = []
    for node, (i, j, height, size) in enumerate(tree, start=4):
        left, right = branches[int(i)], branches[int(j)]
        branches[node] = left + "+" + right
        merges.append(dict(step=node - 3, left=left, right=right, distance=height, size=int(size)))
    return d.rename("rmsd").reset_index(), pd.DataFrame(merges)


def save_tree(contrasts, out):
    pairs, merges = cluster(contrasts)
    write(pairs, out / "fig5_distances.csv")
    write(merges, out / "fig5_merges.csv")


def fit_models(df, out, *, quick=False, prepared=False):
    rows, strata, settings = [], [], []
    with threadpool_limits(limits=2):
        for index, key in enumerate(METRICS):
            vals, support, info = compare_metric(df, key, index, quick, prepared=prepared)
            rows.extend(vals)
            strata.extend(support)
            settings.append(info)
            print(f"{key}: {info['n_blocks']} blocks in {info['n_cells']} cells", flush=True)
    results = pd.DataFrame(rows)
    results["excludes_zero"] = (results.lo > 0) | (results.hi < 0)
    write(results, out / "fig4_contrasts.csv")
    write(pd.concat(strata, ignore_index=True), out / "model_support.csv")
    write(settings, out / "model_fits.csv")
    save_tree(results, out)
