"""/macro nowcasting

Builds a "state of the economy" dashboard from the latest GDP, CPI, unemployment,
and yield-curve data, flags an inverted 10y-2y spread, and prints a templated
summary paragraph.

Usage:
    python skills/nowcasting.py [--out examples/nowcasting_output.png] [--mock]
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
from core.utils import to_yoy, latest_value

SERIES = {
    "GDP": "GDPC1",        # real GDP
    "CPI": "CPIAUCSL",
    "UNRATE": "UNRATE",
    "DGS10": "DGS10",
    "DGS2": "DGS2",
}


def _mock_data(start: str = "2015-01-01") -> dict[str, pd.Series]:
    daily_idx = pd.date_range(start, periods=2400, freq="D")
    monthly_idx = pd.date_range(start, periods=80, freq="MS")
    quarterly_idx = pd.date_range(start, periods=27, freq="QS")
    rng = np.random.default_rng(7)

    gdp = pd.Series(18000 * (1.005 ** np.arange(len(quarterly_idx))) + rng.normal(0, 40, len(quarterly_idx)), index=quarterly_idx)
    cpi = pd.Series(230 * (1.0025 ** np.arange(len(monthly_idx))) + rng.normal(0, 0.3, len(monthly_idx)), index=monthly_idx)
    unrate = pd.Series(4.5 + 2 * np.sin(np.linspace(0, 6, len(monthly_idx))) + rng.normal(0, 0.1, len(monthly_idx)), index=monthly_idx).clip(lower=2.5)
    dgs10 = pd.Series(2.5 + 1.5 * np.sin(np.linspace(0, 4, len(daily_idx))) + rng.normal(0, 0.05, len(daily_idx)), index=daily_idx)
    dgs2 = pd.Series(2.0 + 1.8 * np.sin(np.linspace(0.3, 4.3, len(daily_idx))) + rng.normal(0, 0.05, len(daily_idx)), index=daily_idx)
    return {"GDP": gdp, "CPI": cpi, "UNRATE": unrate, "DGS10": dgs10, "DGS2": dgs2}


def fetch_data(mock: bool = False) -> dict[str, pd.Series]:
    if mock:
        return _mock_data()
    df = fred_series_multi(SERIES.values(), start="2005-01-01")
    return {name: df[sid].dropna() for name, sid in SERIES.items()}


def summarize(data: dict[str, pd.Series]) -> str:
    gdp_date, gdp_val = latest_value(data["GDP"])
    gdp_yoy = to_yoy(data["GDP"], periods_per_year=4).dropna().iloc[-1]
    cpi_date, _ = latest_value(data["CPI"])
    cpi_yoy = to_yoy(data["CPI"], periods_per_year=12).dropna().iloc[-1]
    un_date, un_val = latest_value(data["UNRATE"])
    spread = (data["DGS10"] - data["DGS2"]).dropna()
    spread_date, spread_val = latest_value(spread)
    inverted = spread_val < 0

    lines = [
        f"State of the economy as of {spread_date.date()}:",
        f"- Real GDP ({gdp_date.date()}): {gdp_val:,.0f} (SAAR, chained $), {gdp_yoy:+.1f}% YoY.",
        f"- Headline CPI ({cpi_date.date()}): {cpi_yoy:+.1f}% YoY.",
        f"- Unemployment rate ({un_date.date()}): {un_val:.1f}%.",
        f"- 10y-2y Treasury spread ({spread_date.date()}): {spread_val:+.2f} pp"
        + (" - INVERTED, historically a recession-risk signal." if inverted else " - positive, no inversion signal."),
    ]
    return "\n".join(lines)


def plot_dashboard(data: dict[str, pd.Series], out_path: str) -> None:
    from matplotlib import pyplot as plt

    cs.apply_house_style()
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    start = max(s.index.min() for s in data.values())
    end = max(s.index.max() for s in data.values())

    ax = axes[0, 0]
    ax.plot(data["GDP"].index, data["GDP"].values, color=cs.PALETTE["primary"])
    cs.shade_recessions(ax, start, end)
    ax.set_title("Real GDP (SAAR, chained $)")
    cs.format_date_axis(ax)

    ax = axes[0, 1]
    cpi_yoy = to_yoy(data["CPI"], 12)
    ax.plot(cpi_yoy.index, cpi_yoy.values, color=cs.PALETTE["secondary"])
    cs.shade_recessions(ax, start, end)
    ax.axhline(2.0, color=cs.PALETTE["grid"], linestyle="--", linewidth=1)
    ax.set_title("Headline CPI, YoY % (dashed = 2% target)")
    cs.format_date_axis(ax)

    ax = axes[1, 0]
    ax.plot(data["UNRATE"].index, data["UNRATE"].values, color=cs.PALETTE["tertiary"])
    cs.shade_recessions(ax, start, end)
    ax.set_title("Unemployment Rate (%)")
    cs.format_date_axis(ax)

    ax = axes[1, 1]
    spread = (data["DGS10"] - data["DGS2"]).dropna()
    ax.plot(spread.index, spread.values, color=cs.PALETTE["quaternary"])
    ax.axhline(0, color="black", linewidth=0.8)
    cs.shade_recessions(ax, start, end)
    ax.set_title("10y-2y Treasury Spread (pp)")
    cs.format_date_axis(ax)

    fig.suptitle("Macro Nowcasting Dashboard", fontsize=16, fontweight="bold")
    cs.add_footnote(fig, source="FRED (GDPC1, CPIAUCSL, UNRATE, DGS10, DGS2)")
    cs.save_chart(fig, out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Macro nowcasting dashboard")
    parser.add_argument("--out", default="examples/nowcasting_output.png")
    parser.add_argument("--mock", action="store_true", help="Use synthetic data instead of live FRED calls")
    args = parser.parse_args()

    data = fetch_data(mock=args.mock)
    print(summarize(data))
    plot_dashboard(data, args.out)
    print(f"\nSaved dashboard to {args.out}")


if __name__ == "__main__":
    main()
