"""Optional deterministic comparison of posterior mean tau at 80 and 160 nodes."""

import argparse
from pathlib import Path
import pandas as pd
from threadpoolctl import threadpool_limits
from src.inputs import STAGES, LANDS, METRICS, PAIRS, DATA, read_blocks, ranks
from src.analysis import pair_sample
from src.posterior import Design, Posterior


def diagnostic(d):
    rows = []
    with threadpool_limits(limits=2):
        for key in METRICS:
            z = ranks(d, key, normal=True)
            q = d[z.notna() & d.log_area.notna() & d.land.isin(LANDS) & d[list(STAGES)].any(axis=1)]
            cells = set().union(*(pair_sample(q, a, b).cell.unique() for a, b in PAIRS))
            f = q[q.cell.isin(cells)]
            design = Design(f)
            means = []
            for nodes in [80, 160]:
                p = Posterior(design.matrix(f), z.loc[f.index].to_numpy(), design, nodes=nodes)
                means.append(float(p.weights @ p.grid))
            rows.append(
                dict(
                    metric=key, tau_80=means[0], tau_160=means[1], abs_diff=abs(means[0] - means[1])
                )
            )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=DATA / "raw/blocks.csv")
    args = p.parse_args()
    print(diagnostic(read_blocks(args.input)).to_csv(index=False), end="")
