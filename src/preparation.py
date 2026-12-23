"""Export the cleaned observations, comparison sets and fitted-design inputs."""
import pandas as pd

from .inputs import DATA, LANDS, STAGES, PAIRS, METRICS, ranks
from .analysis import pair_sample


def study_cities(d):
    city_types = pd.read_csv(DATA / "raw/city_types.csv")
    cities = pd.read_csv(DATA / "cities.csv")
    sample = city_types.loc[city_types["城市"].isin(d.city.unique())]
    result = cities.merge(sample, left_on="city_zh", right_on="城市", validate="one_to_one")
    if len(result) != 41 or set(result.city_zh) != set(d.city):
        raise ValueError("Unexpected city join.")
    return result.drop(columns=["城市"])


def export(data, path):
    data.to_csv(path, index=False, encoding="utf-8-sig", lineterminator="\n",
                float_format="%.17g", na_rep="")


def prepare(d, output):
    output.mkdir(parents=True, exist_ok=False)
    export(study_cities(d), output / "city_crosswalk.csv")
    ready = d[["OBJECTID", "city", "land", "JFMJ", "log_area", *STAGES, "labels"]].copy()
    ready["hotspot"] = d.labels.ge(1).astype(int)
    ready["multiple"] = d.labels.ge(2).astype(int)
    ready["far_valid"] = d.far.notna().astype(int)
    ready["entropy_adjusted"] = d.YDHHD.lt(0).astype(int)
    comparisons = []
    fit_scores = {}
    for key in METRICS:
        z = ranks(d, key, normal=True)
        ready[key] = d[key]
        ready["pct_" + key] = ranks(d, key)
        ready["z_" + key] = z
        candidate = d.loc[z.notna() & d.log_area.notna() & d.land.isin(LANDS) & d.labels.gt(0)]
        cells = set()
        for a, b in PAIRS:
            q = pair_sample(candidate, a, b)
            cells.update(q.cell.unique())
            comparisons.append(pd.DataFrame({
                "OBJECTID": q.OBJECTID, "metric": key, "pair": a + "-" + b,
                "side": q[a].map({0: b, 1: a}),
            }))
        index = candidate.index[candidate.cell.isin(cells)]
        ready["fit_" + key] = ready.index.isin(index).astype(int)
        fit_scores["z_" + key] = z.loc[index]
    export(ready, output / "blocks_clean.csv")
    export(pd.concat(comparisons, ignore_index=True), output / "pair_membership.csv")
    fitted = pd.DataFrame(fit_scores).sort_index()
    model = ready.loc[fitted.index, ["OBJECTID", "city", "land", *STAGES, "log_area"]].join(fitted)
    export(model, output / "model_input.csv")


def compare_processed(actual, expected):
    names = {"blocks_clean.csv", "city_crosswalk.csv", "model_input.csv", "pair_membership.csv"}
    for folder in (actual, expected):
        if {f.name for f in folder.glob("*.csv")} != names:
            raise ValueError(f"Unexpected processed file list in {folder}")
    for name in sorted(names):
        pd.testing.assert_frame_equal(pd.read_csv(actual / name), pd.read_csv(expected / name),
                                      atol=1e-10, rtol=1e-12, obj=name)
    print(f"PASS | {len(names)} processed data files")
