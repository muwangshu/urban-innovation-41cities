"""Figure 2 from regenerated source tables. Point and interval locations use the data."""

import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import patheffects
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from .inputs import METRICS, PANEL1


def opening(tables, maps, study):
    def load(stem):
        return pd.read_csv(tables / (stem + ".csv"))

    stats = load("table3").iloc[1]
    city_table = load("fig2a_cities")
    stage_table = load("fig2b_overlap")
    pooled = load("fig2c_pooled")
    city_rows = load("fig2d_cities")
    city_stats = load("fig2d_summary")
    n, h, m = int(city_table.sampled_blocks.sum()), int(stats.blocks), int(stats.multi_n)
    W, H = 183, 149
    mm = 25.4
    ink, muted, grid = "#193039", "#475A62", "#D9E1E2"
    teal, warm, city_dot = "#176A7F", "#AE622F", "#A2C1CA"
    shared_color, single_color = "#286D7C", "#D9E5E6"
    dot_colors = ["#B9D6DA", "#75ACB7", "#367E92", "#123F58"]
    plt.rcParams.update(
        {
            "font.size": 6,
            "text.color": ink,
            "axes.labelcolor": ink,
            "axes.edgecolor": "#93A1A5",
            "axes.linewidth": 0.42,
            "xtick.color": muted,
            "ytick.color": muted,
            "xtick.major.width": 0.45,
            "xtick.major.size": 2.1,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "axes.unicode_minus": True,
            "savefig.facecolor": "white",
            "hatch.linewidth": 0.4,
            "path.simplify": False,
        }
    )
    fig = plt.figure(figsize=(W / mm, H / mm), facecolor="white")

    def ax_mm(left, top, width, height):
        return fig.add_axes([left / W, (H - top - height) / H, width / W, height / H])

    def text_mm(x, top, text, **props):
        style = dict(ha="left", va="center", fontsize=6)
        style.update(props)
        return fig.text(x / W, 1 - top / H, text, **style)

    def header(x, y, letter, title):
        text_mm(x, y, letter, weight="bold", fontsize=8.5)
        text_mm(x + 5.2, y + 0.1, title, weight="bold", fontsize=7)

    def axes_style(ax):
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.set_yticks([])
        ax.tick_params(axis="x", labelsize=5.6, pad=2.2)
        ax.set_axisbelow(True)

    def symbol(x, y, marker, color, size=4, fill=None, edge_width=0.6, line=False):
        if line:
            fig.add_artist(
                Line2D(
                    [(x - 1.8) / W, (x + 1.8) / W],
                    [1 - y / H] * 2,
                    transform=fig.transFigure,
                    color=color,
                    linewidth=0.95,
                    solid_capstyle="round",
                )
            )
        fig.add_artist(
            Line2D(
                [x / W],
                [1 - y / H],
                marker=marker,
                linestyle="none",
                markerfacecolor=fill or color,
                markeredgecolor=color,
                markeredgewidth=edge_width,
                markersize=size,
                transform=fig.transFigure,
            )
        )

    header(1.3, 3.5, "a", f"Hotspot share across {len(city_table)} cities")
    text_mm(
        6.5, 9, f"{h:,} of {n:,} sampled blocks are hotspots ({100 * h / n:.1f}%).", color=muted
    )
    header(97.4, 3.5, "b", "Overlap among innovation stages")
    text_mm(
        102.6,
        9,
        f"{m:,} hotspot blocks ({100 * m / h:.1f}%) have multiple stage labels.",
        color=muted,
    )
    if study:
        settings = json.loads((maps / "layers.json").read_text(encoding="utf-8"))
        windows = settings["windows"]
        cities = (
            pd.read_csv(maps / "points.csv")
            .merge(city_table, on=["city", "city_zh"], validate="one_to_one")
            .set_index("city_zh")
        )
        if len(cities) != len(city_table):
            raise ValueError("Map crosswalk does not cover every city")

        def draw_map(ax, key):
            x0, y0, x1, y1 = windows[key]
            ax.imshow(
                plt.imread(maps / (key + ".png")), extent=[x0, x1, y0, y1], interpolation="lanczos"
            )
            if key != "sea":
                sub = cities[cities.x.between(x0, x1) & cities.y.between(y0, y1)]
                ax.scatter(
                    sub.x,
                    sub.y,
                    s=10 if key == "main" else 15,
                    c=[
                        dot_colors[i] for i in np.digitize(sub.hotspot_blocks_percent, [10, 20, 30])
                    ],
                    linewidths=0.33,
                    edgecolors="#365963",
                    zorder=5,
                )
            ax.set(xlim=(x0, x1), ylim=(y0, y1), xticks=[], yticks=[], aspect="equal")
            for sp in ax.spines.values():
                sp.set_visible(key != "main")
                sp.set_color("#A8B6B6")
                sp.set_linewidth(0.42)

        main = ax_mm(2.5, 12.2, 69.8, 53.4)
        draw_map(main, "main")

        def map_label(ax, city, offset, ha="left", leader=False):
            pt = cities.loc[city]
            arrow = (
                dict(arrowstyle="-", color=muted, lw=0.38, shrinkA=0.6, shrinkB=2.1)
                if leader
                else None
            )
            ann = ax.annotate(
                pt.city,
                (pt.x, pt.y),
                xytext=offset,
                textcoords="offset points",
                ha=ha,
                va="center",
                fontsize=5.1,
                color=ink,
                annotation_clip=False,
                zorder=7,
                arrowprops=arrow,
            )
            ann.set_path_effects([patheffects.withStroke(linewidth=1.25, foreground="white")])

        map_label(main, "乌鲁木齐市", (-3.3, 4), "right")
        map_label(main, "拉萨市", (-3.7, -1.8), "right")
        map_label(main, "北京市", (-3.0, 4.8), "right")
        map_label(main, "哈尔滨市", (3.3, 2))

        # Match the labelled distance at the position of the scale bar.
        scalex, scale_end, scaley, _ = settings["scales"]["main"]
        main.plot(
            [scalex, scale_end], [scaley, scaley], color="#617477", lw=0.65, solid_capstyle="butt"
        )
        for e in (scalex, scale_end):
            main.plot([e, e], [scaley, scaley + 48e3], color="#617477", lw=0.55)
        main.annotate(
            "1,000 km",
            ((scalex + scale_end) / 2, scaley),
            xytext=(0, 2),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=5,
            color=muted,
        )

        sea = ax_mm(4.1, 44.5, 12.2, 19.2)
        draw_map(sea, "sea")
        text_mm(10.2, 64.8, "South China Sea", fontsize=5, ha="center", color=muted)

        def regional(axpos, key, title, label_city, label_offset, label_ha):
            region = windows[key]
            rx, ry, rw, rh = axpos
            ax = ax_mm(rx, ry, rw, rh)
            draw_map(ax, key)
            text_mm(rx + rw * 0.5, ry - 2.35, title, fontsize=5.5, weight="bold", ha="center")
            map_label(ax, label_city, label_offset, label_ha, leader=True)
            xmin, ymin, xmax, ymax = region
            main.add_patch(
                Rectangle(
                    (xmin, ymin),
                    xmax - xmin,
                    ymax - ymin,
                    fill=False,
                    lw=0.5,
                    edgecolor="#586F74",
                    zorder=6,
                )
            )
            return ax

        regional(
            (73.3, 18.1, 20.4, 16.9), "yrd", "Yangtze River delta", "上海市", (-2.6, -5.2), "right"
        )
        regional((73.3, 44.0, 20.4, 16.9), "prd", "Pearl River delta", "深圳市", (-2, -5), "right")

        text_mm(3.4, 70.5, "Hotspot blocks (%)", fontsize=5.8)
        for x, label, color in zip(
            [25.4, 39.2, 57.6, 76.2], ["<10", "10–<20", "20–<30", "≥30"], dot_colors
        ):
            symbol(x, 70.5, "o", "#365963", size=3.4, fill=color, edge_width=0.32)
            text_mm(x + 2.1, 70.5, label, fontsize=5.8)

    else:
        bax = ax_mm(15, 17, 70, 45)
        if len(city_table) <= 8 and all(
            str(x).isascii() and len(str(x)) <= 10 for x in city_table.city
        ):
            bax.barh(
                city_table.city.astype(str),
                city_table.hotspot_blocks_percent,
                color=teal,
                height=0.58,
            )
            bax.set_xlabel("Hotspot blocks (%)")
            bax.set_xlim(0, 100)
        else:
            bax.bar(
                np.arange(1, len(city_table) + 1),
                city_table.hotspot_blocks_percent,
                color=teal,
                width=0.75,
            )
            bax.set_ylabel("Hotspot blocks (%)")
            bax.set_xlabel("City (row in fig2a_cities.csv)")
        bax.spines[["top", "right"]].set_visible(False)
        bax.set_title("City-level shares", size=6)
    # Stage overlaps, with independent row denominators.
    sym_y = 17.7
    symbol(103, sym_y, "s", shared_color, size=4.3)
    text_mm(105.3, sym_y, "Multiple stages", fontsize=5.9)
    symbol(132.1, sym_y, "s", single_color, size=4.3)
    text_mm(134.5, sym_y, "Single stage", fontsize=5.9)
    text_mm(180.9, sym_y, "Blocks", fontsize=5.8, ha="right", weight="bold")
    bax = ax_mm(126.1, 23.5, 43.4, 40.8)
    axes_style(bax)
    bax.set_xlim(0, 100)
    bax.set_ylim(-0.55, 3.55)
    bax.set_xticks([0, 50, 100])
    bax.tick_params(axis="x", labelsize=5.5)
    bax.set_xlabel("Share of each stage’s hotspot blocks (%)", fontsize=5.8, labelpad=3.0)
    for j, r in stage_table.iterrows():
        y = 3 - j
        bax.barh(y, 100, height=0.48, color=single_color, edgecolor="none", zorder=1)
        s = r.multiple_stage_percent
        bax.barh(y, s, height=0.48, color=shared_color, edgecolor="none", zorder=2)
        bax.text(
            s / 2,
            y,
            f"{s:.1f}%",
            va="center",
            ha="center",
            fontsize=6.1,
            color="white",
            weight="bold",
        )
        fy = 23.5 + (3.55 - y) / 4.1 * 40.8
        text_mm(98.7, fy, r.stage, fontsize=5.9)
        text_mm(180.9, fy, f"{r.hotspot_blocks:,}", fontsize=6.2, ha="right")

    header(1.3, 79.1, "c", "Built environment of hotspot and other blocks")
    header(97.4, 79.1, "d", "Variation in hotspot contrasts across cities")
    symbol(8.2, 85.8, "o", teal, size=3.4, line=True)
    text_mm(11.2, 85.8, "Hotspot blocks", fontsize=6)
    symbol(34.1, 85.8, "s", warm, size=3.3, fill="white", line=True)
    text_mm(37.1, 85.8, "Other blocks", fontsize=6)
    text_mm(57.9, 85.8, "Median and interquartile range", fontsize=5.5, color=muted)
    symbol(104.4, 85.8, "o", "#628997", size=2.9, fill=city_dot, edge_width=0.36)
    text_mm(106.7, 85.8, "One city", fontsize=6)
    symbol(123.5, 85.8, "D", ink, size=3.2, edge_width=0.35)
    text_mm(125.8, 85.8, "Median across cities", fontsize=6)
    text_mm(181.0, 85.8, "Higher in hotspots", fontsize=5.6, ha="right", weight="bold")

    top, ht = 90.2, 46.4
    cax = ax_mm(29.8, top, 61.5, ht)
    dax = ax_mm(99.9, top, 67.9, ht)
    for ax in (cax, dax):
        axes_style(ax)
        ax.set_ylim(-0.57, 5.57)
        ax.grid(axis="x", color=grid, linewidth=0.38)
        for i in np.arange(0.5, 5, 1.0):
            ax.axhline(i, color="#E7EBEB", lw=0.32, zorder=0)
    cax.set_xlim(-1.5, 101.5)
    cax.set_xticks([0, 25, 50, 75, 100])
    cax.set_xlabel("Within-city percentile", fontsize=6.2, labelpad=3.0)
    dax.set_xlim(-45, 66)
    dax.set_xticks([-40, -20, 0, 20, 40, 60], labels=["−40", "−20", "0", "+20", "+40", "+60"])
    dax.axvline(0, color="#687C82", lw=0.75, zorder=1)
    dax.set_xlabel("Hotspot minus other blocks (percentile points)", fontsize=6.2, labelpad=3.0)

    if not study:
        dax.set_xlim(-100, 100)
        dax.set_xticks([-100, -50, 0, 50, 100], labels=["−100", "−50", "0", "+50", "+100"])

    def swarm_offsets(values, points_per_x, points_per_y):
        # Only displace points vertically. Keep all observed effects at their exact x coordinate.
        separation = 2.68
        xs = np.asarray(values) * points_per_x
        ys = np.zeros(len(xs))
        placed = []
        for j in np.argsort(xs, kind="stable"):
            neighbours = [i for i in placed if abs(xs[i] - xs[j]) < separation]
            candidates = [0.0]
            for i in neighbours:
                dy = (max(0.0, separation**2 - (xs[i] - xs[j]) ** 2)) ** 0.5 + 0.025
                candidates.extend([ys[i] + dy, ys[i] - dy])
            for pos in sorted(candidates, key=lambda v: (abs(v), -v)):
                if all(
                    (xs[i] - xs[j]) ** 2 + (ys[i] - pos) ** 2 >= separation**2 - 1e-7
                    for i in neighbours
                ):
                    ys[j] = pos
                    break
            placed.append(j)
        return ys / points_per_y

    for j, key in enumerate(PANEL1):
        name = METRICS[key]
        y = 5 - j
        fy = top + (5.57 - y) / 6.14 * ht
        text_mm(28.2, fy, name, fontsize=5.75, ha="right")
        for gr, off, color, marker, fill in [
            ("Hotspot blocks", 0.155, teal, "o", teal),
            ("Other blocks", -0.155, warm, "s", "white"),
        ]:
            row = pooled[(pooled.indicator == name) & (pooled.group == gr)].iloc[0]
            cax.plot(
                [row.p25, row.p75],
                [y + off, y + off],
                color=color,
                lw=1.12,
                solid_capstyle="round",
                zorder=2,
            )
            cax.plot(
                row["median"],
                y + off,
                marker=marker,
                markersize=3.6,
                markerfacecolor=fill,
                markeredgecolor=color,
                markeredgewidth=0.7,
                linestyle="none",
                zorder=3,
            )
        vals = (
            city_rows.loc[city_rows.indicator.eq(name), "difference_percentile_points"]
            .dropna()
            .to_numpy()
        )
        if not len(vals):
            continue
        offsets = swarm_offsets(vals, 67.9 / mm * 72 / np.ptp(dax.get_xlim()), ht / mm * 72 / 6.14)
        if np.max(abs(offsets)) >= 0.46:
            offsets *= 0.45 / np.max(abs(offsets))
        dax.scatter(
            vals, y + offsets, s=6.0, c=city_dot, edgecolors="#618591", linewidths=0.33, zorder=3
        )
        row = city_stats.iloc[j]
        dax.plot(
            row.median_difference,
            y - 0.285,
            marker="D",
            markersize=3.5,
            markerfacecolor=ink,
            markeredgecolor="white",
            markeredgewidth=0.38,
            zorder=4,
        )
        text_mm(181, fy, f"{row.positive} / {row.valid_cities}", fontsize=6.2, ha="right")

    return fig
