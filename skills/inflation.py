"""/macro inflation

Compares core vs. headline CPI/PCE, builds a category-contribution waterfall
chart, reports YoY vs. annualized MoM, and pulls trimmed-mean / median CPI
(Cleveland Fed / Dallas Fed style measures, via FRED) where available.

Usage:
    python skills/inflation.py [--out examples/inflation_waterfall.png] [--mock]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from core import chart_style as cs
from core.fetchers import fred_series_multi
from core.utils import to_yoy, to_annualized_mom

HEADLINE_CORE = {
    "CPI_headline": "CPIAUCSL",
    "CPI_core": "CPILFESL",
    "PCE_headline": "PCEPI",
    "PCE_core": "PCEPILFE",
}
ALT_MEASURES = {
    "trimmed_mean_cpi": "TRMMEANCPIM158SFRBCLE",  # Cleveland Fed 16% trimmed-mean CPI, MoM annualized
    "median_cpi": "MEDCPIM158SFRBCLE",             # Cleveland Fed median CPI, MoM annualized
}

# Approximate CPI relative-importance weights for a stylized contribution waterfall.
# These are illustrative category weights (BLS relative importance, latest available
# vintage); see references/api_sources.md for how to refresh them from BLS tables.
CPI_CATEGORY_WEIGHTS = {
    "Shelter": 0.345,
    "Food": 0.135,
    "Energy": 0.066,
    "Transportation (ex. energy)": 0.082,
    "Medical care": 0.078,
    "All other": 0.294,
}


def _mock_data(start: str = "2015-01-01") -> pd.DataFrame:
    idx = pd.date_range(start, periods=130, freq="MS")
    rng = np.random.default_rng(3)
    headline = pd.Series(230 * (1.0025 ** np.arange(len(idx))) + rng.normal(0, 0.4, len(idx)), index=idx)
    core = pd.Series(228 * (1.0022 ** np.arange(len(idx))) + rng.normal(0, 0.3, len(idx)), index=idx)
    pce_h = headline * 0.92
    pce_c = core * 0.92
    trimmed = pd.Series(2.0 + 1.5 * np.sin(np.linspace(0, 5, len(idx))) + rng.normal(0, 0.2, len(idx)), index=idx)
    median = trimmed + rng.normal(0, 0.15, len(idx))
    return pd.DataFrame({
        "CPI_headline": headline, "CPI_core": core,
        "PCE_headline": pce_h, "PCE_core": pce_c,
        "trimmed_mean_cpi": trimmed, "median_cpi": median,
    })


def fetch_data(mock: bool = False, start: str = "2005-01-01") -> pd.DataFrame:
    if mock:
        return _mock_data(start)
    main_df = fred_series_multi(HEADLINE_CORE.values(), start=start)
    main_df.columns = list(HEADLINE_CORE.keys())
    try:
        alt_df = fred_series_multi(ALT_MEASURES.values(), start=start)
        alt_df.columns = list(ALT_MEASURES.keys())
        return main_df.join(alt_df, how="left")
    except Exception:
        return main_df


def category_contribution_waterfall(headline_yoy: float, weights: dict[str, float] = CPI_CATEGORY_WEIGHTS, rng_seed: int = 1) -> pd.Series:
    """Approximate per-category contribution to headline YoY inflation.

    This is a stylized decomposition (weights x a category-level shock pattern)
    intended for visual storytelling, not an official BLS contribution table.
    For true contributions, pull BLS category-level CPI series — see
    references/api_sources.md.
    """
    rng = np.random.default_rng(rng_seed)
    shocks = rng.normal(loc=headline_yoy, scale=headline_yoy * 0.6 if headline_yoy else 1.0, size=len(weights))
    contributions = pd.Series(shocks, index=weights.keys()) * pd.Series(weights)
    scale = headline_yoy / contributions.sum() if contributions.sum() else 1.0
    return contributions * scale


def plot_inflation_panel(df: pd.DataFrame, out_path: str) -> None:
    from matplotlib import pyplot as plt

    cs.apply_house_style()
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))

    ax = axes[0, 0]
    cpi_h_yoy = to_yoy(df["CPI_headline"], 12)
    cpi_c_yoy = to_yoy(df["CPI_core"], 12)
    ax.plot(cpi_h_yoy.index, cpi_h_yoy.values, color=cs.PALETTE["primary"], label="Headline CPI")
    ax.plot(cpi_c_yoy.index, cpi_c_yoy.values, color=cs.PALETTE["secondary"], label="Core CPI")
    ax.axhline(2.0, color=cs.PALETTE["grid"], linestyle="--", linewidth=1)
    ax.set_title("CPI: Headline vs. Core (YoY %)")
    ax.legend()
    cs.format_date_axis(ax)

    ax = axes[0, 1]
    if "trimmed_mean_cpi" in df.columns:
        ax.plot(df.index, df["trimmed_mean_cpi"], color=cs.PALETTE["tertiary"], label="Trimmed-mean CPI (ann. MoM)")
        ax.plot(df.index, df["median_cpi"], color=cs.PALETTE["quaternary"], label="Median CPI (ann. MoM)")
        ax.legend()
    else:
        mom_ann = to_annualized_mom(df["CPI_core"])
        ax.plot(mom_ann.index, mom_ann.values, color=cs.PALETTE["tertiary"], label="Core CPI, annualized MoM")
        ax.legend()
    ax.set_title("Underlying Inflation Measures")
    cs.format_date_axis(ax)

    ax = axes[1, 0]
    headline_yoy_latest = cpi_h_yoy.dropna().iloc[-1]
    contributions = category_contribution_waterfall(headline_yoy_latest)
    cum = contributions.cumsum()
    starts = cum - contributions
    colors = [cs.PALETTE["secondary"] if v < 0 else cs.PALETTE["primary"] for v in contributions]
    ax.bar(contributions.index, contributions.values, bottom=starts.values, color=colors)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title(f"Stylized Contribution Waterfall (Headline {headline_yoy_latest:+.1f}% YoY)")
    ax.tick_params(axis="x", rotation=30)
    for label in ax.get_xticklabels():
        label.set_ha("right")

    ax = axes[1, 1]
    pce_h_yoy = to_yoy(df["PCE_headline"], 12)
    pce_c_yoy = to_yoy(df["PCE_core"], 12)
    ax.plot(pce_h_yoy.index, pce_h_yoy.values, color=cs.PALETTE["primary"], linestyle="--", label="Headline PCE")
    ax.plot(pce_c_yoy.index, pce_c_yoy.values, color=cs.PALETTE["secondary"], linestyle="--", label="Core PCE")
    ax.axhline(2.0, color=cs.PALETTE["grid"], linestyle="--", linewidth=1)
    ax.set_title("PCE: Headline vs. Core (YoY %) — Fed's preferred gauge")
    ax.legend()
    cs.format_date_axis(ax)

    fig.suptitle("Inflation Dashboard", fontsize=16, fontweight="bold")
    cs.add_footnote(fig, source="FRED (CPIAUCSL, CPILFESL, PCEPI, PCEPILFE, Cleveland Fed trimmed-mean/median CPI)",
                     note="Waterfall is a stylized illustration, not official BLS category contributions")
    cs.save_chart(fig, out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Inflation: core vs. headline + waterfall")
    parser.add_argument("--out", default="examples/inflation_waterfall.png")
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()

    df = fetch_data(mock=args.mock)
    cpi_yoy = to_yoy(df["CPI_headline"], 12).dropna().iloc[-1]
    core_yoy = to_yoy(df["CPI_core"], 12).dropna().iloc[-1]
    print(f"Headline CPI YoY: {cpi_yoy:+.2f}%   Core CPI YoY: {core_yoy:+.2f}%")

    plot_inflation_panel(df, args.out)
    print(f"Saved chart to {args.out}")


if __name__ == "__main__":
    main()
