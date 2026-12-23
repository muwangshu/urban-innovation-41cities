"""Redraw all quantitative panels from aggregate CSVs. Never read manuscript images."""

import matplotlib

matplotlib.use("Agg")
from matplotlib import colors, font_manager, patches
import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import leaves_list, linkage
import numpy as np
import pandas as pd

from .inputs import STAGES, SHORT, METRICS, DATA
from .opening import opening
from .study_map import study_map

PALETTE = ["#0072B2", "#009E73", "#D55E00", "#CC79A7"]
INK = "#172832"


def distributions(tables):
    stats = pd.read_csv(tables / "fig3_quartiles.csv").set_index(["indicator", "group"])
    density = pd.read_csv(tables / "fig3_density.csv")
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.75), sharey=True)
    fig.subplots_adjust(left=0.086, right=0.985, bottom=0.13, top=0.914, wspace=0.23, hspace=0.62)
    for ax, (key, title) in zip(axes.flat, METRICS.items()):
        for x, (tag, col) in enumerate(zip(STAGES, PALETTE)):
            g = density.loc[density.metric.eq(key) & density.stage.eq(tag)]
            row = stats.loc[(title, tag)]
            width = 0.255 * g.density / g.density.max()
            pale = np.array(colors.to_rgb(col)) * 0.47 + 0.53
            ax.fill_betweenx(g.percentile, x - width, x + width, color=pale, ec=col, lw=0.65)
            ax.plot([x, x], [row.p25, row.p75], lw=1.2, c=INK, solid_capstyle="round")
            ax.scatter(
                [x], [row["median"]], s=12, facecolors="white", edgecolors=INK, lw=0.65, zorder=4
            )
        ax.axhline(50, c="#9DA3A5", lw=0.55, ls=(0, (2, 3)), zorder=0)
        ax.set(xlim=(-0.48, 3.48), ylim=(-2, 102), yticks=[0, 50, 100])
        ax.set_title(title, size=8.9, weight="bold", pad=5)
        ax.set_xticks(
            range(4), list(SHORT.values()), rotation=20, ha="right", rotation_mode="anchor"
        )
        ax.tick_params(length=2.5, pad=3, labelsize=7.2)
    for ax in axes[:, 0]:
        ax.set_ylabel("Within-city percentile", size=8)
    return fig


def fmt(value):
    return (f"{value:.2f}" if 0 < abs(value) < 0.1 else f"{value:.1f}").replace("-", "−")


def matrices(tables):
    e = pd.read_csv(tables / "fig4_contrasts.csv")
    bound = max(5.0, 5 * np.ceil(e["median"].abs().max() / 5))
    cmap = colors.LinearSegmentedColormap.from_list(
        "blue_orange",
        [(0, "#4691B8"), (0.26, "#AACFDF"), (0.5, "#F8F8F4"), (0.74, "#F4D8A0"), (1, "#E5A536")],
    )
    norm = colors.Normalize(-bound, bound)
    fig, axes = plt.subplots(3, 2, figsize=(7.3, 7.52))
    fig.subplots_adjust(left=0.117, right=0.983, top=0.957, bottom=0.115, hspace=0.49, wspace=0.46)
    for ax, (key, title) in zip(axes.flat, METRICS.items()):
        entries = {}
        for r in e.loc[e.metric.eq(key)].itertuples():
            entries[r.left, r.right] = (r.median, r.lo, r.hi)
            entries[r.right, r.left] = (-r.median, -r.hi, -r.lo)
        for i, left in enumerate(STAGES):
            for j, right in enumerate(STAGES):
                face = "#F0F1EF" if i == j else cmap(norm(entries[left, right][0]))
                ax.add_patch(patches.Rectangle((j - 0.483, i - 0.472), 0.966, 0.944, fc=face, lw=0))
                if i == j:
                    ax.text(j, i, "—", color="#879497", va="center", ha="center", size=9)
                    continue
                value, lo, hi = entries[left, right]
                clear = lo > 0 or hi < 0
                ax.text(
                    j,
                    i - 0.145,
                    ("+" if value > 0 else "") + fmt(value),
                    size=8.25,
                    ha="center",
                    va="center",
                    weight="bold" if clear else "normal",
                )
                if clear:
                    ax.scatter(j + 0.35, i - 0.195, s=6, c=INK, lw=0)
                ax.text(j, i + 0.20, f"[{fmt(lo)}, {fmt(hi)}]", size=6.0, ha="center", va="center")
        ax.set(xlim=(-0.5, 3.5), ylim=(3.5, -0.5))
        ax.set_xticks(range(4), list(SHORT.values()), fontsize=7.05)
        ax.set_yticks(range(4), list(SHORT.values()), fontsize=7.25)
        ax.tick_params(length=0, pad=2.6)
        ax.set_title(title, fontsize=9.6, weight="bold", pad=5)
        ax.spines[:].set_visible(False)
    bar = fig.colorbar(
        plt.cm.ScalarMappable(norm, cmap),
        cax=fig.add_axes([0.121, 0.055, 0.335, 0.012]),
        orientation="horizontal",
        ticks=[-bound, 0, bound],
    )
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=2, pad=1, labelsize=7)
    fig.text(
        0.289, 0.015, "Posterior median difference (percentile points)", ha="center", size=7.15
    )
    fig.text(0.512, 0.055, "●  Pointwise 95% posterior credible interval excludes 0", size=7)
    fig.text(0.512, 0.028, "[lo, hi]  Pointwise 95% posterior credible interval", size=7)
    return fig


def dendrogram(tables):
    d = pd.read_csv(tables / "fig5_distances.csv").rmsd.to_numpy()
    tree = linkage(d, method="average")
    np.testing.assert_allclose(tree[:, 2], pd.read_csv(tables / "fig5_merges.csv").distance)
    fig, ax = plt.subplots(figsize=(6.35, 2.15))
    fig.subplots_adjust(left=0.158, right=0.96, bottom=0.317, top=0.94)
    order = leaves_list(tree)
    positions = {idx: 3 - i for i, idx in enumerate(order)}
    heights = dict.fromkeys(range(4), 0.0)
    hmax = max(tree[-1, 2], 1)
    for node, (a, b, h, _) in enumerate(tree, start=4):
        ax.plot(
            [heights[a], h, h, heights[b]],
            [positions[a], positions[a], positions[b], positions[b]],
            lw=1.45,
            c=PALETTE[0] if node < 6 else "#5A6267",
        )
        positions[node] = (positions[a] + positions[b]) / 2
        heights[node] = h
        ax.text(
            h + 0.011 * hmax,
            positions[node],
            f"{h:.2f}",
            ha="left",
            va="center",
            size=8.4,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.08),
        )
    ax.set_yticks([3, 2, 1, 0], [list(SHORT.values())[i] for i in order])
    ax.set(xlim=(0, hmax * 1.145), ylim=(-0.34, 3.34))
    ax.tick_params(axis="y", length=0, pad=5)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel(
        "Merge distance (RMSD across six indicators, within-city percentile points)", size=8.2
    )
    return fig


def draw(tables, destination, mode, maps=DATA / "maps", dpi=420):
    study = mode in ("full", "replay")
    destination.mkdir(exist_ok=True)
    font = (
        "Arial"
        if any(f.name == "Arial" for f in font_manager.fontManager.ttflist)
        else "DejaVu Sans"
    )
    style = {
        "font.family": font,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.size": 8.4,
        "axes.edgecolor": "#4B545A",
        "axes.linewidth": 0.6,
        "text.color": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
    }
    plots = {
        "Fig2": lambda: opening(tables, maps, study),
        "Fig3": lambda: distributions(tables),
        "Fig4": lambda: matrices(tables),
        "Fig5": lambda: dendrogram(tables),
    }
    if study:
        plots["Fig1"] = lambda: study_map(tables, maps)
    for stem, function in plots.items():
        with plt.rc_context(style):
            fig = function()
            if not study:
                mark = "Synthetic demonstration" if mode == "demo" else "Custom analysis"
                fig.text(0.997, 0.002, mark, size=5, ha="right", va="bottom", color="#833A18")
            name = stem if study else mode + "_" + stem
            fig.savefig(
                destination / (name + ".pdf"),
                dpi=dpi,
                metadata={"Title": name, "CreationDate": None, "ModDate": None},
            )
            fig.savefig(destination / (name + ".png"), dpi=dpi)
            plt.close(fig)
