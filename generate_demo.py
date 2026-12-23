"""Generate a fictional extract for the same processing code, with no study rows."""

from pathlib import Path
import argparse
import numpy as np
from src.inputs import LANDS, TYPES, write


def synthetic():
    rng = np.random.default_rng(20261211)
    records = []
    for c, city in enumerate(["City A", "City B", "City C"]):
        for land_idx, land in enumerate(LANDS + ["高教用地"]):
            # Balance all six pairs, add non-focal labels, include reference blocks.
            groups = (
                ["K", "S", "R", "A"] * 4
                + ["KS", "KR", "SA", "SR", "RA", "KRA"]
                + [""] * (10 + 2 * c)
            )
            for j, flags in enumerate(groups):
                area = rng.uniform(0.1, 2.2) * 1e6
                urban = rng.normal(
                    0.5 * ("K" in flags) + 0.3 * bool(flags) - 0.35 * (land_idx == 2), 0.64
                )
                row = dict(
                    OBJECTID=100001 + len(records),
                    DSMC=city,
                    ZYDLX=land,
                    JFMJ=area,
                    QYSL=rng.poisson(area / 1e6 * np.exp(6 + urban)),
                    JZMD=0 if j == 27 else rng.uniform(0.05, 0.57),
                    PJJZGD=rng.uniform(3, 54),
                    MRJL=np.exp(0.55 * urban + rng.normal(0, 0.29)),
                    YDHHD=-1e-8 if j == 23 else rng.uniform(0.2, 2.4),
                    DTFGBL=0
                    if c == 2
                    else np.clip(np.round(4 + 2 * urban + rng.normal(0, 2)) * 10, 0, 100),
                    SYSSDYX=rng.uniform(0.02, 0.70),
                )
                rng.random()  # Preserve the original draw sequence for the remaining fields.
                row["距离公共中心距离"] = 1000 * np.exp(
                    1 - 0.6 * urban + 0.45 * ("S" in flags) + rng.normal(0, 0.33)
                )
                for tag, field in TYPES.items():
                    row[field + "热点"] = int(
                        rng.integers(2, 4) if tag in flags else rng.integers(0, 2)
                    )
                    row[field + "主体"] = rng.poisson(4 if tag in flags else 0.4)
                records.append(row)
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new filename.")
    write(synthetic(), args.out)
