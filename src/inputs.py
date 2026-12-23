"""Read the study export or a compatible file. No data download is performed."""

from pathlib import Path
from hashlib import file_digest
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.special import ndtri

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
STAGES = dict(
    K="Knowledge production",
    S="Business incubation",
    R="Technological R&D",
    A="Industrial application",
)
SHORT = dict(K="Knowledge", S="Incubation", R="R&D", A="Application")
TYPES = dict(K="知识", S="服务", R="产业", A="应用")
PAIRS = tuple(combinations(STAGES, 2))
METRICS = dict(
    firm="Firm density",
    far="Estimated gross FAR",
    mix="Land-use mix entropy",
    metro="Metro population coverage",
    shops_div="Commercial diversity",
    dist="Distance to public center",
)
UNITS = dict(
    firm="firms per km2", far="ratio", mix="entropy", metro="percent", shops_div="index", dist="km"
)
PANEL1 = ("firm", "far", "metro", "dist", "shops_div", "mix")
LANDS = ["城镇住宅用地", "商业服务业设施用地", "工业用地"]
LAND_NAMES = dict(
    zip(LANDS + ["高教用地"], ["residential", "commercial", "industrial", "higher_ed"])
)
RAW_SHA = "5a41e228f8f23269c181402af876819652fe369111c66a127e35edba3442828c"
RAW_FILE = Path("data/raw/blocks.csv")
NUMERIC = [
    "JFMJ",
    "QYSL",
    "JZMD",
    "PJJZGD",
    "MRJL",
    "YDHHD",
    "DTFGBL",
    "SYSSDYX",
    "距离公共中心距离",
    "LWMD",
] + [s + t for s in TYPES.values() for t in ("热点", "主体")]
COLUMNS = ["OBJECTID", "DSMC", "ZYDLX", *NUMERIC]


def digest(path):
    with Path(path).open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def write(frame, path):
    pd.DataFrame(frame).to_csv(
        path, index=False, encoding="utf-8-sig", lineterminator="\n", float_format="%.15g"
    )


def read_blocks(path, *, verify_source=False):
    """Accept extra fields. Read only the 21 columns listed in the data dictionary."""
    if verify_source and digest(path) != RAW_SHA:
        raise ValueError(
            "Different input file. Use the exact study export for full mode or custom for a new extract."
        )
    d = pd.read_csv(path, usecols=COLUMNS, na_values=["<Null>"], encoding="utf-8-sig")
    d = d.rename(columns={"DSMC": "city", "ZYDLX": "land"})
    for col in ("city", "land"):
        d[col] = d[col].astype("str").str.strip().replace("", np.nan)
    if d.empty or d.OBJECTID.isna().any() or not d.OBJECTID.is_unique or d.city.isna().any():
        raise ValueError("Expected nonempty records with unique OBJECTID and nonempty DSMC.")
    for col in NUMERIC:
        d[col] = pd.to_numeric(d[col].replace(r"^\s*$", np.nan, regex=True), errors="raise")
        if np.isinf(d[col]).any():
            raise ValueError(f"Non-finite input in {col}")
    for tag, field in TYPES.items():
        g, n = d[field + "热点"], d[field + "主体"]
        if (
            not g.isin([-1, 0, 1, 2, 3]).all()
            or n.isna().any()
            or (n < 0).any()
            or (n % 1 != 0).any()
        ):
            raise ValueError(f"Check the grades and counts for {tag}.")
        d[tag] = g.ge(2).astype(int)
    d["cell"] = d.city + "／" + d.land
    area = d.JFMJ.where(d.JFMJ.gt(0))
    d["log_area"] = np.log(area)
    d["firm"] = d.QYSL / area * 1e6
    d["far"] = d.MRJL.where(d[["JZMD", "PJJZGD", "MRJL"]].gt(0).all(axis=1))
    d["mix"] = d.YDHHD.clip(lower=0)
    d["metro"] = d.DTFGBL
    d["shops_div"] = d.SYSSDYX
    d["dist"] = d["距离公共中心距离"] / 1000
    d["labels"] = d[list(STAGES)].sum(axis=1)
    return d


def ranks(d, key, *, normal=False):
    """Section 3.3. Rank all valid blocks before any hotspot filter."""
    g = d.groupby("city")[key]
    r = g.rank(method="average") - 0.5
    n = g.transform("count")
    if key == "metro" or (normal and key in ("shops_div", "dist")):
        r = r.where(g.transform("nunique").ge(2))
    return pd.Series(ndtri(r / n), index=d.index) if normal else 100 * r / n
