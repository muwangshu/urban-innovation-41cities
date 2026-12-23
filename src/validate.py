"""Recompute aggregate-derived panels and compare fresh outputs to frozen tables."""

import shutil
import numpy as np
import pandas as pd
from .analysis import save_tree
from .inputs import LAND_NAMES, METRICS, PAIRS, ROOT, STAGES, write
from .tables import city_outputs, city_summary, derive_overlaps

SOURCE = ROOT / "source_data"


def replay(out):
    """Use aggregate sufficient inputs for graphics. No regression in this mode."""

    def get(stem):
        return pd.read_csv(SOURCE / (stem + ".csv"))

    for stem in (
        "city_profile",
        "fig2c_pooled",
        "fig3_quartiles",
        "fig3_density",
        "model_fits",
        "model_support",
        "sample_flow",
        "case_evidence",
    ):
        shutil.copyfile(SOURCE / (stem + ".csv"), out / (stem + ".csv"))
    cities = get("city_profile")
    cities["hotspot_pct"] = 100 * cities.hotspots / cities.blocks
    city_outputs(cities, out, True)
    table = get("table3")
    for code in ["multi", *LAND_NAMES.values()]:
        table[code + "_pct"] = 100 * table[code + "_n"] / table.blocks
    write(table, out / "table3.csv")
    write(derive_overlaps(table), out / "fig2b_overlap.csv")
    cap = get("entity_capture")
    cap["captured_pct"] = 100 * cap.any_hotspot_entities / cap.all_entities
    write(cap, out / "entity_capture.csv")
    detail = get("fig2d_cities")
    delta = detail.hotspot_median_percentile - detail.other_median_percentile
    detail["difference_percentile_points"] = delta
    detail["included_in_panel_d"] = delta.notna()
    write(detail, out / "fig2d_cities.csv")
    write(city_summary(detail), out / "fig2d_summary.csv")
    e = get("fig4_contrasts")
    e["excludes_zero"] = (e.lo > 0) | (e.hi < 0)
    write(e, out / "fig4_contrasts.csv")
    save_tree(e, out)


def require(test, message):
    if not test:
        raise ValueError(message)


def compare(tables, expected):
    files = sorted(expected.glob("*.csv"))
    require(
        files and {p.name for p in files} == {p.name for p in tables.glob("*.csv")},
        "Expected and computed file lists differ.",
    )
    checked = []
    for path in files:
        actual = pd.read_csv(tables / path.name)
        ref = pd.read_csv(path)
        if list(actual.columns) != list(ref.columns) or actual.shape != ref.shape:
            raise ValueError(f"{path.name}: shape or columns differ")
        peak = 0.0
        for col in actual.columns:
            if pd.api.types.is_float_dtype(ref[col]):
                diff = (actual[col] - ref[col]).abs()
                if diff.notna().any():
                    peak = max(peak, float(diff.max()))
                np.testing.assert_allclose(
                    actual[col],
                    ref[col],
                    rtol=1e-10,
                    atol=1e-6,
                    equal_nan=True,
                    err_msg=f"{path.name}: {col}",
                )
            else:
                pd.testing.assert_series_equal(
                    actual[col], ref[col], check_exact=True, obj=f"{path.name}: {col}"
                )
        checked.append({"file": path.name, "rows": len(ref), "max_abs_difference": peak})
    return checked


def checks(tables, mode):
    def read(stem):
        return pd.read_csv(tables / (stem + ".csv"))

    e = read("fig4_contrasts")
    s = read("model_support")
    t = read("table3")
    city = read("city_profile")
    require(
        len(e) == 36
        and set(zip(e.metric, e.pair)) == {(k, a + "-" + b) for k in METRICS for a, b in PAIRS},
        "Incomplete contrasts",
    )
    require((e.lo <= e["median"]).all() and (e["median"] <= e.hi).all(), "Misordered intervals")
    require((s[["n_left", "n_right"]] >= 3).all().all(), "Unsupported pair or cell")
    require(not s.duplicated(["metric", "pair", "city", "land"]).any(), "Repeated cell")
    for r in e.itertuples():
        sub = s[(s.metric == r.metric) & (s.pair == r.pair)]
        require(
            (sub.n_left.sum(), sub.n_right.sum(), len(sub), sub.city.nunique())
            == (r.n_left, r.n_right, r.n_cells, r.n_cities),
            "Cell counts disagree",
        )
        require(
            r.n_left + r.n_right == r.n_blocks and r.left + "-" + r.right == r.pair,
            "Pair totals or labels disagree",
        )
    require(
        (city.blocks.sum(), city.hotspots.sum(), city.multi.sum())
        == (t.blocks[0], t.blocks[1], t.multi_n[1]),
        "Inconsistent sample totals",
    )
    require(list(city[list(STAGES)].sum()) == list(t.blocks[2:]), "Stage totals disagree")
    heights = read("fig5_merges").distance
    require(len(heights) == 3 and heights.is_monotonic_increasing, "Check merge order")
    if mode in ("full", "replay"):
        require(
            (len(city), t.blocks[0], t.blocks[1], t.multi_n[1]) == (41, 32720, 4715, 1482),
            "Study sample differs",
        )
        require(
            read("fig2d_summary").positive.tolist() == [37, 35, 26, 6, 12, 20],
            "Fig. 2d signs differ",
        )
        require(list(heights.round(2)) == [5.33, 6.36, 7.89], "Study merge heights differ")
        require(
            e.draws.value_counts().to_dict() == {65536: 28, 32768: 6, 262144: 2},
            "Study posterior sample sizes differ",
        )
        require(not e.loc[e.metric == "mix", "excludes_zero"].any(), "Check mix intervals")
        expected = SOURCE
    elif mode == "demo":
        expected = ROOT / "reference/demo"
    else:
        expected = None
    return {
        "status": "PASS",
        "mode": mode,
        "blocks": int(t.blocks[0]),
        "hotspots": int(t.blocks[1]),
        "multilabel": int(t.multi_n[1]),
        "cities": len(city),
        "contrasts": len(e),
        "support_rows": len(s),
        "merge_distances": heights.tolist(),
        "reference_comparisons": compare(tables, expected) if expected else [],
    }
