"""README figures. Colours: categorical slots 1-2 of the dataviz reference palette, neutral ink for single series."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import polars as pl

BLUE, ORANGE, NEUTRAL = "#257de0", "#f47230", "#7a7a7a"
INK, INK_2, GRID = "#191919", "#666666", "#e6e6e6"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson interval for a proportion k / n."""
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def _rates(d: pl.DataFrame, band: str, outcome: str, order: list[str]) -> pl.DataFrame:
    t = d.group_by(band).agg(pl.col(outcome).sum().alias("k"), pl.len().alias("n"))
    t = pl.DataFrame({band: order}).join(t.with_columns(pl.col(band).cast(pl.String)), on=band, how="left").fill_null(0)
    lo_hi = [wilson(int(k), int(n)) for k, n in zip(t["k"], t["n"])]
    return t.with_columns((pl.col("k") / pl.col("n")).alias("rate"), pl.Series("lo", [a for a, _ in lo_hi]), pl.Series("hi", [b for _, b in lo_hi]))


def _style(ax: plt.Axes) -> None:
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(INK_2)
    ax.tick_params(colors=INK_2, length=0, labelsize=9)
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_ylim(0, 0.8)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8], ["0%", "20%", "40%", "60%", "80%"])


def _bars(ax: plt.Axes, x: np.ndarray, t: pl.DataFrame, color: str, width: float) -> None:
    r, lo, hi = t["rate"].to_numpy(), t["lo"].to_numpy(), t["hi"].to_numpy()
    ax.bar(x, r, width=width, color=color, zorder=2)
    ax.errorbar(x, r, yerr=[r - lo, hi - r], fmt="none", ecolor=INK_2, elinewidth=1, capsize=0, zorder=3)
    for xi, ri in zip(x, r):
        ax.text(xi, ri + 0.012, f"{ri:.0%}", ha="center", va="bottom", fontsize=8.5, color=INK, zorder=4,
                bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none"))


def _titles(ax: plt.Axes, title: str, subtitle: str) -> None:
    ax.text(0, 1.17, title, transform=ax.transAxes, fontsize=11, color=INK, fontweight="bold", va="bottom")
    ax.text(0, 1.03, subtitle, transform=ax.transAxes, fontsize=9, color=INK_2, va="bottom", linespacing=1.3)


def three_steps(runs: pl.DataFrame, path: Path) -> pl.DataFrame:
    """Figure 1: picked-out rate by speed at the cross (discovery vs held-out) and won-the-ball rate by
    distance to the nearest goal-side defender (picked-out runners, all 20 matches).

    `runs` is confirmation_runs.parquet (one row per tagged cross runner: split, speed, y, sep, rec).
    Returns the plotted numbers (for the README text and a table view).
    """
    speed_order = ["< 2", "2-4", "4-6", "6+"]
    sep_order = ["≤ 2 m", "2-4 m", "4+ m"]
    d = runs.with_columns(
        pl.col("speed").cut([2, 4, 6], labels=speed_order, left_closed=True).alias("speed_band"),
        pl.col("sep").cut([2, 4], labels=sep_order).alias("sep_band"),
    )
    a_disc = _rates(d.filter(pl.col("split") == "discovery"), "speed_band", "y", speed_order)
    a_held = _rates(d.filter(pl.col("split") == "confirmation"), "speed_band", "y", speed_order)
    b = _rates(d.filter(pl.col("y") == 1), "sep_band", "rec", sep_order)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [4, 3], "wspace": 0.18})
    x = np.arange(len(speed_order))
    w = 0.3
    _bars(ax1, x - w / 2 - 0.01, a_disc, BLUE, w)
    _bars(ax1, x + w / 2 + 0.01, a_held, ORANGE, w)
    _style(ax1)
    ax1.set_xticks(x, [f"{s} m/s\n(n = {n1} / {n2})" for s, n1, n2 in zip(speed_order, a_disc["n"], a_held["n"])])
    ax1.set_xlabel("Runner's speed at the moment of the cross", color=INK_2, fontsize=9)
    ax1.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=BLUE), plt.Rectangle((0, 0), 1, 1, color=ORANGE)],
               labels=["discovery (10 matches)", "held-out (10 matches)"], frameon=False, fontsize=9, loc="upper left")
    _titles(ax1, "1. The cross is aimed at runners arriving at speed",
            "Share of cross runners picked out by the cross.\nSame pattern in matches held out before testing (confirmed).")

    xb = np.arange(len(sep_order))
    _bars(ax2, xb, b, NEUTRAL, 0.42)
    _style(ax2)
    ax2.set_xticks(xb, [f"{s}\n(n = {n})" for s, n in zip(sep_order, b["n"])])
    ax2.set_xlabel("Nearest goal-side defender at the moment of the cross", color=INK_2, fontsize=9)
    _titles(ax2, "2. They win it when nobody is within 4 m",
            "Share of picked-out runners who win the ball.\nAll 20 matches; exploratory (threshold chosen after looking).")
    fig.text(0.01, -0.04, "Bars: share; lines: 95% Wilson intervals. 746 tagged cross runners in 482 open-play crosses, "
             "20 A-League 2024/25 matches (SkillCorner).", fontsize=8, color=INK_2)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return pl.concat([
        a_disc.rename({"speed_band": "band"}).with_columns(pl.lit("picked out | discovery").alias("panel")),
        a_held.rename({"speed_band": "band"}).with_columns(pl.lit("picked out | held-out").alias("panel")),
        b.rename({"sep_band": "band"}).with_columns(pl.lit("won the ball | picked out, all 20").alias("panel")),
    ]).select("panel", "band", "k", "n", "rate", "lo", "hi")
