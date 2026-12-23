"""Refit Figs. 4 and 5 from the model matrix and check all model results."""
from pathlib import Path
from datetime import datetime
import argparse
import pandas as pd
from src.inputs import DATA, ROOT
from src.analysis import fit_models
from src.validate import SOURCE


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path,
                   default=ROOT / "runs" / datetime.now().strftime("model_%Y%m%d_%H%M%S"))
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    d = pd.read_csv(DATA / "processed/model_input.csv")
    if not d.OBJECTID.is_unique or len(d) != 2864:
        raise ValueError("Expected the fitted model input with one row per block.")
    d["cell"] = d.city + "／" + d.land
    fit_models(d, args.out, prepared=True)
    for name in ["model_fits", "model_support", "fig4_contrasts", "fig5_distances", "fig5_merges"]:
        filename = name + ".csv"
        pd.testing.assert_frame_equal(pd.read_csv(args.out / filename),
                                      pd.read_csv(SOURCE / filename),
                                      atol=1e-6, rtol=1e-10, obj=name)
    print("PASS | six fits, 36 comparisons and three merges")


if __name__ == "__main__":
    main()
