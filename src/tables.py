"""Table 3, Figures 1 to 3, city profiles and case evidence."""

from pathlib import Path
import numpy as np
import pandas as pd
from matplotlib.mlab import GaussianKDE

from .preparation import case_crosswalk
from .inputs import DATA, STAGES, TYPES, LAND_NAMES, METRICS, UNITS, PANEL1, ranks, write, digest

CASE_FILE = Path("data/raw/case_ids.csv")
CASE_SHA = "48bb362aa26db8963a3cf8938ddd4c0500df53fde3347b1ae4dd5fd83ab896b7"
REGIONS = ["East", "Central", "West", "Northeast"]


def table3_and_capture(d, out):
    hot = d.labels.ge(1)
    if not hot.any() or hot.all() or not d[list(STAGES)].any().all():
        raise ValueError("The analysis requires all four stages and a non-hotspot reference group.")
    multi = d.labels.ge(2)
    scopes = {"All urban blocks": pd.Series(True, index=d.index), "All innovation hotspots": hot}
    scopes.update({name: d[t].eq(1) for t, name in STAGES.items()})
    rows, capture = [], []
    for group, mask in scopes.items():
        sample = d.loc[mask]
        row = dict(
            group=group,
            blocks=len(sample),
            cities=sample.city.nunique(),
            multi_n=int(multi[mask].sum()),
            multi_pct=100 * multi[mask].mean(),
        )
        for land, code in LAND_NAMES.items():
            n = int(sample.land.eq(land).sum())
            row[code + "_n"] = n
            row[code + "_pct"] = 100 * n / len(sample)
        rows.append(row)
    for t, name in STAGES.items():
        counts = d[TYPES[t] + "主体"]
        total = counts.sum()
        observed = counts[hot].sum()
        capture.append(
            dict(
                stage=name,
                all_entities=total,
                any_hotspot_entities=observed,
                captured_pct=100 * observed / total if total else np.nan,
            )
        )
    write(rows, out / "table3.csv")
    write(capture, out / "entity_capture.csv")
    return pd.DataFrame(rows)


def derive_overlaps(t):
    rows = []
    for name in STAGES.values():
        row = t.loc[t.group.eq(name)].iloc[0]
        n, shared = int(row.blocks), int(row.multi_n)
        rows.append(
            dict(
                stage=name,
                hotspot_blocks=n,
                single_stage_blocks=n - shared,
                multiple_stage_blocks=shared,
                multiple_stage_percent=100 * shared / n,
            )
        )
    return pd.DataFrame(rows)


def city_profiles(d, study):
    base = d.assign(hot=d.labels.ge(1), multi=d.labels.ge(2)).groupby("city")
    cities = base.agg(
        blocks=("OBJECTID", "size"),
        area_km2=("JFMJ", "sum"),
        hotspots=("hot", "sum"),
        multi=("multi", "sum"),
    )
    cities["area_km2"] /= 1e6
    cities["hotspot_pct"] = 100 * cities.hotspots / cities.blocks
    cities[list(STAGES)] = base[list(STAGES)].sum()
    if study:
        meta = pd.read_csv(DATA / "cities.csv")
        if set(cities.index) != set(meta.city_zh):
            raise ValueError("The 41 study city names do not match the lookup.")
        cols = ["city", "city_zh", "region", "admin", "tier", "code", "longitude", "latitude"]
        return (
            meta[cols]
            .merge(cities.rename_axis("city_zh").reset_index(), on="city_zh", validate="one_to_one")
            .sort_values("code")
        )
    return cities.reset_index().rename(columns={"city": "city_zh"}).assign(city=lambda x: x.city_zh)


def city_outputs(cities, out, study):
    cols = ["city", "city_zh"] + (["longitude", "latitude"] if study else [])
    a = cities[cols + ["blocks", "hotspots", "hotspot_pct"]].copy()
    a.columns = cols + ["sampled_blocks", "hotspot_blocks", "hotspot_blocks_percent"]
    write(a.sort_values("city"), out / "fig2a_cities.csv")
    if study:
        r = (
            cities.groupby("region")
            .agg(cities=("city", "size"), blocks=("blocks", "sum"), hotspots=("hotspots", "sum"))
            .loc[REGIONS]
        )
        r.loc["Total"] = r.sum()
        r["block_pct"] = 100 * r.blocks / r.loc["Total", "blocks"]
        r["hotspot_pct"] = 100 * r.hotspots / r.blocks
        r["share_of_hotspots_pct"] = 100 * r.hotspots / r.loc["Total", "hotspots"]
        write(r.reset_index(), out / "regions.csv")
        sums = ["blocks", "area_km2", "hotspots", *STAGES, "multi"]
        full = cities[["city", "region", "admin", "tier", *sums, "hotspot_pct"]].copy()
        total = {col: cities[col].sum() for col in sums}
        total.update(
            city="Total",
            region=f"{cities.region.nunique()} regions",
            admin=f"{len(cities)} cities",
            tier=f"{cities.tier.nunique()} tiers",
            hotspot_pct=100 * total["hotspots"] / total["blocks"],
        )
        write(pd.concat([full, pd.DataFrame([total])]), out / "city_totals.csv")
        si = cities[["city", "code", "longitude", "latitude", "blocks"]].copy()
        si["class"] = np.digitize(si.blocks, [250, 500, 1000, 1500])
        write(si, out / "fig1_cities.csv")


def city_summary(details):
    rows = []
    for key in PANEL1:
        name = METRICS[key]
        y = details.loc[details.indicator.eq(name), "difference_percentile_points"].dropna()
        rows.append(
            dict(
                indicator=name,
                valid_cities=len(y),
                positive=int((y > 1e-9).sum()),
                tied=int((y.abs() <= 1e-9).sum()),
                negative=int((y < -1e-9).sum()),
                median_difference=y.median(),
            )
        )
    return pd.DataFrame(rows)


def describe(d, cities, out):
    hot = d.labels.gt(0)
    lookup = cities.set_index("city_zh").city.to_dict()
    pooled, by_city, stage_stats, density, audit = [], [], [], [], []
    for key in PANEL1:
        label = METRICS[key]
        p = ranks(d, key)
        audit.append(
            dict(
                metric=key,
                blocks=len(d),
                valid=int(p.count()),
                invalid_before_city_filter=int(d[key].isna().sum()),
                excluded_by_city_filter=int(d[key].count() - p.count()),
                cities=int(d.loc[p.notna(), "city"].nunique()),
            )
        )
        groups = {"Hotspot blocks": hot, "Other blocks": ~hot}
        groups.update({t: d[t].eq(1) for t in STAGES})
        for group, mask in groups.items():
            x = p[mask].dropna()
            if x.empty:
                raise ValueError(f"No observations for {key} in {group}")
            q1, q2, q3 = x.quantile([0.25, 0.5, 0.75])
            rec = dict(
                indicator=label,
                group=group,
                valid_blocks=len(x),
                valid_cities=d.loc[x.index, "city"].nunique(),
                p25=q1,
                median=q2,
                p75=q3,
                raw_median=d.loc[x.index, key].median(),
                raw_unit=UNITS[key],
            )
            if group in STAGES:
                stage_stats.append(rec)
                grid = np.linspace(x.min(), x.max(), 100)
                pdf = (
                    GaussianKDE(x.to_numpy(), bw_method=0.18).evaluate(grid)
                    if x.nunique() > 1
                    else np.ones(100)
                )
                density.append(
                    pd.DataFrame(dict(metric=key, stage=group, percentile=grid, density=pdf))
                )
            else:
                pooled.append(rec)
        g = p.groupby([d.city, hot])
        m = g.median().unstack().reindex(columns=[False, True])
        n = g.count().unstack().reindex(columns=[False, True]).fillna(0)
        for city, row in m.iterrows():
            by_city.append(
                dict(
                    indicator=label,
                    city=lookup[city],
                    city_zh=city,
                    hotspot_valid_blocks=int(n.loc[city, True]),
                    other_valid_blocks=int(n.loc[city, False]),
                    hotspot_median_percentile=row[True],
                    other_median_percentile=row[False],
                    difference_percentile_points=row[True] - row[False],
                    included_in_panel_d=bool(row.notna().all()),
                )
            )
    write(pooled, out / "fig2c_pooled.csv")
    write(by_city, out / "fig2d_cities.csv")
    write(city_summary(pd.DataFrame(by_city)), out / "fig2d_summary.csv")
    write(stage_stats, out / "fig3_quartiles.csv")
    write(pd.concat(density, ignore_index=True), out / "fig3_density.csv")
    write(audit, out / "sample_flow.csv")


def case_evidence(d, annotations, out):
    """Section 5. Join the two Caohejing blocks to the case crosswalk."""
    if digest(annotations) != CASE_SHA:
        raise ValueError("Unexpected case ID file. Check data/raw/case_ids.csv.")
    ann = case_crosswalk(d, annotations)
    ids = ann.loc[ann["案例名称"].eq("上海 · 漕河泾科技创业中心、漕河泾国际孵化中心")]
    site = d.merge(
        ids, left_on=["OBJECTID", "city"], right_on=["OBJECTID", "DSMC"], validate="one_to_one"
    )
    if len(site) != 2 or set(site.land) != {"商业服务业设施用地"}:
        raise ValueError("Unexpected Caohejing crosswalk.")
    value = np.average(site.LWMD * 1e3, weights=site.JFMJ)
    write(
        [
            dict(
                case="Shanghai Caohejing",
                evidence="Area-weighted block calculation",
                n_blocks=len(site),
                road_km_per_km2=value,
                source="Section 5, CAUPD and project crosswalk",
            ),
            dict(
                case="Shanghai Silicon Alley",
                evidence="Quoted case statistic",
                n_blocks=None,
                road_km_per_km2=30.9,
                source="Section 5, CAUPD (2025), p. 35",
            ),
        ],
        out / "case_evidence.csv",
    )


def summarize(d, out, *, study=False, annotations=None):
    t = table3_and_capture(d, out)
    write(derive_overlaps(t), out / "fig2b_overlap.csv")
    cities = city_profiles(d, study)
    write(cities, out / "city_profile.csv")
    city_outputs(cities, out, study)
    describe(d, cities, out)
    if study:
        case_evidence(d, annotations, out)
