"""Shared house style for all macro-toolkit charts: palette, fonts, recession
shading, and a footnote convention so every chart in examples/ (and every chart a
user generates) looks like it came from the same report.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

from core.utils import infer_recession_periods

PALETTE = {
    "primary": "#1F4E79",     # deep blue — headline series
    "secondary": "#C0504D",   # brick red — comparison / core series
    "tertiary": "#9BBB59",    # olive green — third series
    "quaternary": "#8064A2",  # muted purple — fourth series
    "accent": "#F79646",      # orange — highlight / flagged values
    "grid": "#D9D9D9",
    "recession": "#BFBFBF",
}

LINE_COLORS = [PALETTE["primary"], PALETTE["secondary"], PALETTE["tertiary"], PALETTE["quaternary"], PALETTE["accent"]]

FONT_FAMILY = "DejaVu Sans"  # ships with matplotlib; avoids missing-font fallback warnings


def apply_house_style() -> None:
    """Call once per script before plotting."""
    plt.rcParams.update({
        "font.family": FONT_FAMILY,
        "font.size": 11,
        "axes.titlesize": 14,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
        "axes.edgecolor": "#404040",
        "axes.grid": True,
        "grid.color": PALETTE["grid"],
        "grid.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "legend.frameon": False,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
    })


def shade_recessions(ax, start: pd.Timestamp, end: pd.Timestamp, nber_dates: list | None = None) -> None:
    """Grey-shade NBER recession periods that overlap [start, end] on `ax`."""
    for rec_start, rec_end in infer_recession_periods(nber_dates=nber_dates):
        if rec_end < start or rec_start > end:
            continue
        ax.axvspan(max(rec_start, start), min(rec_end, end), color=PALETTE["recession"], alpha=0.4, zorder=0, linewidth=0)


def add_footnote(fig, source: str, note: str | None = None) -> None:
    """Add a small bottom-left footnote citing data source(s), matching policy-brief conventions."""
    text = f"Source: {source}"
    if note:
        text += f"  |  {note}"
    fig.text(0.01, 0.01, text, fontsize=8, color="#595959", ha="left", va="bottom")


def format_date_axis(ax, freq: str = "auto") -> None:
    """Apply consistent date tick formatting."""
    locator = mdates.AutoDateLocator()
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))


def new_figure(figsize: tuple[float, float] = (10, 6)):
    apply_house_style()
    fig, ax = plt.subplots(figsize=figsize)
    return fig, ax


def save_chart(fig, path: str, dpi: int = 150) -> None:
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
