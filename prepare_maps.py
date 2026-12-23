"""Optional rebuild of the display-resolution map layers from licensed 2024 shapefiles."""

import argparse
from pathlib import Path
import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
import geopandas as gpd
from pyproj import Geod, Transformer
from scipy.optimize import brentq
from shapely.geometry import box
from src.inputs import DATA, digest, write

AEA = "+proj=aea +lat_1=25 +lat_2=47 +lat_0=0 +lon_0=105 +datum=WGS84 +units=m +no_defs"
YRD = ["Shanghai", "Suzhou", "Wuxi", "Changzhou", "Nanjing", "Hangzhou", "Ningbo", "Hefei"]
PRD = ["Guangzhou", "Foshan", "Dongguan", "Shenzhen"]


def only(root, pattern):
    files = list(root.glob(pattern))
    if len(files) != 1:
        raise ValueError(f"Expected one file matching {pattern} under the selected map folder.")
    return files[0]


def scale(x0, y, km):
    inv = Transformer.from_crs(AEA, 4326, always_xy=True)
    geod = Geod(ellps="WGS84")
    start = inv.transform(x0, y)

    def difference(x):
        return geod.inv(*start, *inv.transform(x, y))[2] - 1000 * km

    return [x0, brentq(difference, x0 + km * 700, x0 + km * 1500), y, km]


def canvas(bounds, width):
    x0, y0, x1, y1 = bounds
    height = round(width * (y1 - y0) / (x1 - x0))
    fig = plt.figure(figsize=(width / 500, height / 500), dpi=500, facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    return fig, ax


def pixels(fig, ax, bounds):
    x0, y0, x1, y1 = bounds
    ax.set(xlim=(x0, x1), ylim=(y0, y1), aspect="auto")
    fig.canvas.draw()
    rgb = np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy()
    plt.close(fig)
    return rgb


def render(out, key, bounds, width, tol, layers):
    national, provinces, dashes, sample = layers
    cut = box(*bounds)
    si = key.startswith("si")
    local = key.endswith(("yrd", "prd"))

    def inside(s, polygons=False):
        g = s[s.intersects(cut)].intersection(cut).simplify(tol, preserve_topology=True)
        if polygons:
            g = g[g.geom_type.isin(["Polygon", "MultiPolygon"])]
        return g[~g.is_empty]

    fig, ax = canvas(bounds, width)

    def plot(g, **kwargs):
        if len(g):
            g.plot(ax=ax, **kwargs)

    plot(inside(national.geometry, True), color="#EEEFEA" if si else "#F0F3F1", edgecolor="none")
    plot(inside(provinces.boundary), color="#B2C1BE" if si else "#C6D0CF", linewidth=0.29)
    if local:
        plot(inside(sample.boundary), color="#B9C7C7", linewidth=0.32)
    plot(inside(national.boundary), color="#829590", linewidth=0.37)
    plot(inside(dashes.geometry), color="#546F71", linewidth=0.46 if key.endswith("sea") else 0.34)
    Image.fromarray(pixels(fig, ax, bounds)).save(out / (key + ".png"))
    if si and not key.endswith("sea"):
        # A city index for each display pixel lets the reader change sample-size classes.
        fig, ax = canvas(bounds, width)
        g = inside(sample.geometry, True)
        colors = [(i / 255, 0, 0) for i in g.index]
        g.plot(ax=ax, color=colors, edgecolor="none", antialiased=False)
        plane = pixels(fig, ax, bounds)[:, :, 0]
        plane[plane == 255] = 0
        if not set(np.unique(plane)).issubset({0, *sample.index}):
            raise ValueError("Unexpected mask value")
        if key == "si_main" and len(np.unique(plane)) != 42:
            raise ValueError("The national display must contain 41 cities and background.")
        Image.fromarray(plane).save(out / (key + "_index.png"))


def build(root, out):
    out.mkdir(parents=True, exist_ok=False)
    names = dict(
        country="国界/*.shp",
        provinces="*省级边界/*.shp",
        sea="九段线/*.shp",
        prefectures="*地市级边界/*.shp",
    )
    files = {k: only(root, v) for k, v in names.items()}
    national, provinces, dashes, prefectures = [
        gpd.read_file(p).to_crs(AEA) for p in files.values()
    ]
    m = pd.read_csv(DATA / "cities.csv").sort_values("code")
    pts = gpd.GeoSeries(gpd.points_from_xy(m.longitude, m.latitude), crs=4326).to_crs(AEA)
    prefectures.index = prefectures["区划码"].astype(int)
    sample = prefectures.loc[m.map_code].copy()
    sample.index = pd.RangeIndex(1, len(sample) + 1)
    anchor = sample.geometry.representative_point()
    pc = pd.DataFrame(
        dict(
            city=m.city,
            city_zh=m.city_zh,
            slot=sample.index.to_numpy(),
            x=pts.x,
            y=pts.y,
            ax=anchor.x.to_numpy(),
            ay=anchor.y.to_numpy(),
        )
    )
    write(pc, out / "points.csv")

    def extent(region, px, py, areas=False):
        geom = sample.geometry if areas else pts
        selected = geom.iloc[np.flatnonzero(m.city.isin(region))]
        a, b, c, d = selected.total_bounds
        return [a - px, b - py, c + px, d + py]

    windows = dict(
        main=([-2750000, 1790000, 2370000, 6020000], 1800, 3200),
        sea=([180000, 230000, 2110000, 2730000], 500, 2300),
        yrd=(extent(YRD, 37000, 63000), 670, 450),
        prd=(extent(PRD, 33000, 30000), 670, 450),
        si_main=([-2750000, 1790000, 3430000, 6000000], 3340, 1400),
        si_yrd=(extent(YRD, 65000, 42000, True), 1710, 170),
        si_prd=(extent(PRD, 50000, 27000, True), 1710, 100),
        si_sea=([180000, 170000, 2110000, 2780000], 850, 850),
    )
    settings = {
        "crs": AEA,
        "windows": {},
        "scales": {"main": scale(-780000, 1950000, 1000)},
        "sources": {
            k: {ext: digest(p.with_suffix(ext)) for ext in [".shp", ".dbf", ".shx", ".prj"]}
            for k, p in files.items()
        },
    }
    for key, (b, pixels_w, tol) in windows.items():
        print(key, flush=True)
        render(out, key, b, pixels_w, tol, (national, provinces, dashes, sample))
        settings["windows"][key] = [float(v) for v in b]
        if key in ["si_main", "si_prd", "si_yrd"]:
            km = dict(si_main=500, si_prd=25, si_yrd=100)[key]
            settings["scales"][key] = scale(
                b[0] + 0.046 * (b[2] - b[0]), b[1] + 0.065 * (b[3] - b[1]), km
            )
    (out / "layers.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--boundaries", required=True, type=Path, help="Parent of the four shapefile folders"
    )
    parser.add_argument("--out", type=Path, required=True, help="A new directory")
    args = parser.parse_args()
    build(args.boundaries, args.out)
