"""/macro cross-country

Pulls World Bank indicators (PPP-adjusted GDP per capita, debt-to-GDP) for a set
of countries, indexes them for comparison, and charts them side by side.

Usage:
    python skills/cross_country.py --countries USA,DEU,JPN,CHN [--out examples/cross_country_output.png] [--mock]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from core import chart_style as cs
from core.fetchers import world_bank_indicator
from core.utils import index_to_base

INDICATORS = {
    "gdp_per_capita_ppp": "NY.GDP.PCAP.PP.KD",
    "debt_to_gdp": "GC.DOD.TOTL.GD.ZS",
}

DEFAULT_COUNTRIES = ["USA", "DEU", "JPN", "CHN"]


def _mock_data(countries: list[str], start_year: int = 1995) -> dict[str, pd.DataFrame]:
    years = pd.date_range(f"{start_year}-01-01", periods=29, freq="YS")
    rng = np.random.default_rng(5)
    gdp = pd.DataFrame(index=years)
    debt = pd.DataFrame(index=years)
    for i, c in enumerate(countries):
        growth = 1.01 + 0.005 * i
        gdp[c] = 20000 * (growth ** np.arange(len(years))) + rng.normal(0, 200, len(years))
        debt[c] = 50 + 20 * np.sin(np.linspace(0, 3, len(years)) + i) + rng.normal(0, 2, len(years))
    return {"gdp_per_capita_ppp": gdp, "debt_to_gdp": debt}


def fetch_data(countries: list[str], mock: bool = False, start_year: int = 1995) -> dict[str, pd.DataFrame]:
    if mock:
        return _mock_data(countries, start_year)
    return {name: world_bank_indicator(code, countries, start_year=start_year) for name, code in INDICATORS.items()}


def plot_cross_country(data: dict[str, pd.DataFrame], countries: list[str], out_path: str) -> None:
    from matplotlib import pyplot as plt

    cs.apply_house_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.5))
    colors = cs.LINE_COLORS

    gdp = data["gdp_per_capita_ppp"]
    for i, c in enumerate(countries):
        if c not in gdp.columns:
            continue
        indexed = index_to_base(gdp[c].dropna())
        ax1.plot(indexed.index, indexed.values, color=colors[i % len(colors)], label=c)
    ax1.axhline(100, color="black", linewidth=0.6)
    ax1.set_title("GDP per Capita, PPP-adjusted (indexed = 100 at first year)")
    ax1.legend()
    cs.format_date_axis(ax1)

    debt = data["debt_to_gdp"]
    for i, c in enumerate(countries):
        if c not in debt.columns:
            continue
        s = debt[c].dropna()
        ax2.plot(s.index, s.values, color=colors[i % len(colors)], label=c)
    ax2.set_title("Central Government Debt-to-GDP (%)")
    ax2.legend()
    cs.format_date_axis(ax2)

    fig.suptitle("Cross-Country Comparison", fontsize=16, fontweight="bold")
    cs.add_footnote(fig, source="World Bank (NY.GDP.PCAP.PP.KD, GC.DOD.TOTL.GD.ZS)")
    cs.save_chart(fig, out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Cross-country macro comparison")
    parser.add_argument("--countries", default=",".join(DEFAULT_COUNTRIES), help="Comma-separated ISO3 codes, e.g. USA,DEU,JPN,CHN")
    parser.add_argument("--out", default="examples/cross_country_output.png")
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()

    countries = [c.strip().upper() for c in args.countries.split(",")]
    data = fetch_data(countries, mock=args.mock)

    for c in countries:
        if c in data["gdp_per_capita_ppp"].columns:
            latest = data["gdp_per_capita_ppp"][c].dropna().iloc[-1]
            print(f"{c}: GDP per capita (PPP, latest) = {latest:,.0f}")

    plot_cross_country(data, countries, args.out)
    print(f"Saved chart to {args.out}")


if __name__ == "__main__":
    main()
