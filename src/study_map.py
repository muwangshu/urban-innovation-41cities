"""Fig. 1. Shade indexed display layers using computed block totals."""

import json
import numpy as np
import pandas as pd
from PIL import Image
from scipy.ndimage import maximum_filter, minimum_filter
import matplotlib.pyplot as plt
from matplotlib import colors, patheffects as pe, patches

PALETTE = ["#B1D3CD", "#76B4AC", "#439393", "#216D78", "#113F55"]
INK = "#1C3941"
OFFSETS = {
    "Ürümqi": (4, 6),
    "Lhasa": (-6, 7),
    "Beijing": (-2, 8),
    "Tianjin": (6, -5),
    "Shijiazhuang": (-5, -7),
    "Taiyuan": (-4, 3),
    "Hohhot": (-7, 6),
    "Shenyang": (5, 3),
    "Dalian": (6, -4),
    "Changchun": (-4, 4),
    "Harbin": (8, 5),
    "Fuzhou": (6, 3),
    "Xiamen": (7, 0),
    "Nanchang": (5, -6),
    "Jinan": (-4, -9),
    "Qingdao": (5, 4),
    "Zhengzhou": (-7, 1),
    "Wuhan": (-8, 2),
    "Changsha": (-4, -7),
    "Nanning": (-6, -8),
    "Haikou": (5, -5),
    "Chongqing": (-13, -16),
    "Chengdu": (-7, 5),
    "Guiyang": (-5, 0),
    "Kunming": (-7, 5),
    "Xi’an": (6, -6),
    "Lanzhou": (-5, -9),
    "Xining": (-6, 6),
    "Yinchuan": (-6, 4),
}
DETAILS = {
    "si_yrd": {
        "Hefei": (0, 0),
        "Nanjing": (-13, 14),
        "Changzhou": (-4, 18),
        "Suzhou": (5, 15),
        "Wuxi": (0, -22),
        "Shanghai": (12, -6),
        "Ningbo": (11, -5),
        "Hangzhou": (-28, -4),
    },
    "si_prd": {"Foshan": (-16, -3), "Guangzhou": (0, 0), "Dongguan": (14, 6), "Shenzhen": (0, -16)},
}


def study_map(tables, maps):
    settings = json.loads((maps / "layers.json").read_text(encoding="utf-8"))
    bounds = settings["windows"]
    pts = (
        pd.read_csv(maps / "points.csv")
        .merge(pd.read_csv(tables / "fig1_cities.csv"), on="city", validate="one_to_one")
        .set_index("city")
    )
    if set(pts.index) != set(OFFSETS).union(*[set(group) for group in DETAILS.values()]):
        raise ValueError("The map requires labels for all 41 study cities")
    rgb = np.array([colors.to_rgb(x) for x in PALETTE]) * 255
    key = np.zeros((42, 3), dtype=np.uint8)
    key[pts.slot] = rgb[pts["class"]]
    fig = plt.figure(figsize=(7.3, 8.1))

    def panel(name, xywh):
        ax = fig.add_axes(xywh)
        x0, y0, x1, y1 = bounds[name]
        raster = np.array(Image.open(maps / (name + ".png")))[:, :, :3].copy()
        if name != "si_sea":
            ix = np.array(Image.open(maps / (name + "_index.png")))
            raster[ix > 0] = key[ix[ix > 0]]
            edge = (maximum_filter(ix, 3) != minimum_filter(ix, 3)) & (ix > 0)
            raster[edge] = [124, 154, 155]
        ax.imshow(raster, extent=(x0, x1, y0, y1), interpolation="lanczos")
        ax.set(xlim=(x0, x1), ylim=(y0, y1), xticks=[], yticks=[])
        for sp in ax.spines.values():
            sp.set(visible=True, color="#9AAEAF", linewidth=0.5)
        if name == "si_sea":
            return ax
        a, b, y, km = settings["scales"][name]
        ax.plot([a, b], [y, y], lw=0.7, c="#455C63", marker="|", ms=3)
        ax.annotate(
            f"{km} km",
            ((a + b) / 2, y),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            va="bottom",
            size=5.7,
            color=INK,
        )
        labels = OFFSETS if name == "si_main" else DETAILS[name]
        for city, (dx, dy) in labels.items():
            pt = pts.loc[city]
            arrow = (
                dict(arrowstyle="-", lw=0.39, color="#51696D", shrinkA=0.8, shrinkB=1.1)
                if abs(dx) + abs(dy) > 13
                else None
            )
            light = not (dx or dy) and int(pt["class"]) >= 3
            ann = ax.annotate(
                city,
                (pt.ax, pt.ay),
                xytext=(dx, dy),
                textcoords="offset points",
                ha="center" if dx == 0 else "right" if dx < 0 else "left",
                va="center",
                size=6.5 if name == "si_main" else 6.85,
                color="white" if light else INK,
                arrowprops=arrow,
                zorder=7,
            )
            if dx or dy:
                ann.set_path_effects([pe.withStroke(linewidth=1.6, foreground="white")])
        return ax

    main = panel("si_main", [0.017, 0.378, 0.966, 0.579])
    for name, letter in zip(["si_yrd", "si_prd"], "bc"):
        x0, y0, x1, y1 = bounds[name]
        main.add_patch(
            patches.Rectangle(
                (x0, y0), x1 - x0, y1 - y0, fill=False, ec="#975832", lw=0.8, ls=(0, (2, 2))
            )
        )
        main.annotate(
            letter,
            (x1, y1),
            xytext=(2, 2),
            textcoords="offset points",
            weight="bold",
            fontsize=7,
            color="#975832",
        )
    sea = panel("si_sea", [0.776, 0.394, 0.18, 0.222])
    sea.set_title("South China Sea Islands", size=6.2, pad=3)
    panel("si_yrd", [0.015, 0.062, 0.472, 0.275])
    panel("si_prd", [0.513, 0.062, 0.472, 0.275])
    for x, y, c, s in [
        (0.018, 0.978, "a", "Study cities in China"),
        (0.018, 0.354, "b", "Yangtze River Delta"),
        (0.516, 0.354, "c", "Pearl River Delta"),
    ]:
        fig.text(x, y, c, fontsize=10, weight="bold", color=INK)
        fig.text(x + 0.027, y, s, fontsize=8.6, color=INK)
    fig.text(0.018, 0.031, "Sampled urban blocks per city", size=7.1, weight="bold", va="center")
    for x, col, txt in zip(
        [0.25, 0.347, 0.455, 0.568, 0.712, 0.821],
        PALETTE + ["#EEEFEA"],
        ["<250", "250–499", "500–999", "1,000–1,499", "≥1,500", "Outside the sample"],
    ):
        fig.add_artist(
            patches.Rectangle(
                (x, 0.024), 0.025, 0.014, transform=fig.transFigure, fc=col, ec="#8CA4A4", lw=0.45
            )
        )
        fig.text(x + 0.032, 0.031, txt, size=6.6, va="center")
    return fig
