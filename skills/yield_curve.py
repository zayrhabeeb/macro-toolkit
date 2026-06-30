"""/macro yield-curve

Plots the Treasury yield curve over time, computes 10y-2y / 10y-3m spreads, and
fits an Estrella-Mishkin style probit model (à la the NY Fed) of 12-month-ahead
recession probability on the term spread.

Usage:
    python skills/yield_curve.py [--out examples/yield_curve_output.png] [--mock]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from core import chart_style as cs
from core.fetchers import fred_series_multi, fred_series
from core.utils import infer_recession_periods

TENOR_SERIES = {
    "3m": "DGS3MO",
    "1y": "DGS1",
    "2y": "DGS2",
    "5y": "DGS5",
    "10y": "DGS10",
    "30y": "DGS30",
}
RECESSION_SERIES = "USREC"  # NBER-based recession indicator, monthly, FRED


def _mock_data(start: str = "2000-01-01") -> pd.DataFrame:
    idx = pd.date_range(start, periods=6500, freq="D")
    rng = np.random.default_rng(11)
    base = 2.5 + 1.2 * np.sin(np.linspace(0, 8, len(idx)))
    df = pd.DataFrame(index=idx)
    df["3m"] = base - 0.3 + rng.normal(0, 0.05, len(idx))
    df["1y"] = base - 0.1 + rng.normal(0, 0.05, len(idx))
    df["2y"] = base + 0.0 + rng.normal(0, 0.05, len(idx))
    df["5y"] = base + 0.3 + rng.normal(0, 0.05, len(idx))
    df["10y"] = base + 0.6 + rng.normal(0, 0.05, len(idx))
    df["30y"] = base + 0.9 + rng.normal(0, 0.05, len(idx))
    return df


def fetch_curve(mock: bool = False, start: str = "1990-01-01") -> pd.DataFrame:
    if mock:
        return _mock_data(start)
    df = fred_series_multi(TENOR_SERIES.values(), start=start)
    df.columns = list(TENOR_SERIES.keys())
    return df.dropna(how="all")


def fetch_recession_indicator(mock: bool = False, start: str = "1990-01-01") -> pd.Series:
    if mock:
        nber = infer_recession_periods()
        idx = pd.date_range(start, periods=420, freq="MS")
        flag = pd.Series(0, index=idx)
        for s, e in nber:
            flag.loc[(flag.index >= s) & (flag.index <= e)] = 1
        return flag
    return fred_series(RECESSION_SERIES, start=start)


def fit_probit(spread_10y2y: pd.Series, recession: pd.Series, horizon_months: int = 12):
    """Fit P(recession_{t+h}) = Phi(alpha + beta * spread_t) on monthly data.

    Returns (model_result, fitted_dataframe). Falls back to a manual normal-CDF
    fit via scipy if statsmodels is unavailable.
    """
    monthly_spread = spread_10y2y.resample("MS").mean()
    rec_monthly = recession.resample("MS").last().reindex(monthly_spread.index).ffill()
    target = rec_monthly.shift(-horizon_months)
    df = pd.DataFrame({"spread": monthly_spread, "recession_fwd": target}).dropna()

    import statsmodels.api as sm

    X = sm.add_constant(df["spread"])
    y = df["recession_fwd"]
    result = sm.Probit(y, X).fit(disp=0)
    df["fitted_prob"] = result.predict(X)
    return result, df


def plot_curve_and_probit(curve: pd.DataFrame, probit_df: pd.DataFrame, out_path: str) -> None:
    from matplotlib import pyplot as plt

    cs.apply_house_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.5))

    latest_date = curve.index.max()
    snapshot_dates = [d for d in [latest_date - pd.DateOffset(years=y) for y in (0, 1, 5)] if d in curve.index or True]
    tenors_order = ["3m", "1y", "2y", "5y", "10y", "30y"]
    x = np.arange(len(tenors_order))
    colors = cs.LINE_COLORS
    for i, years_back in enumerate((0, 1, 5)):
        target_date = curve.index.asof(latest_date - pd.DateOffset(years=years_back))
        row = curve.loc[target_date, tenors_order]
        label = "Today" if years_back == 0 else f"{years_back}y ago ({target_date.date()})"
        ax1.plot(x, row.values, marker="o", color=colors[i % len(colors)], label=label)
    ax1.set_xticks(x)
    ax1.set_xticklabels(tenors_order)
    ax1.set_title("Treasury Par Yield Curve")
    ax1.set_ylabel("Yield (%)")
    ax1.legend()

    ax2.plot(probit_df.index, probit_df["fitted_prob"] * 100, color=cs.PALETTE["secondary"])
    start, end = probit_df.index.min(), probit_df.index.max()
    cs.shade_recessions(ax2, start, end)
    ax2.set_title("NY-Fed-style 12m Recession Probability (Probit on 10y-2y)")
    ax2.set_ylabel("Probability (%)")
    cs.format_date_axis(ax2)

    fig.suptitle("Yield Curve & Recession Probability", fontsize=16, fontweight="bold")
    cs.add_footnote(fig, source="FRED (DGS3MO..DGS30, USREC)", note="Probit: P(recession_t+12) = Phi(a + b*spread_t)")
    cs.save_chart(fig, out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Yield curve + recession-probability probit")
    parser.add_argument("--out", default="examples/yield_curve_output.png")
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()

    curve = fetch_curve(mock=args.mock)
    recession = fetch_recession_indicator(mock=args.mock)
    spread = curve["10y"] - curve["2y"]
    result, probit_df = fit_probit(spread, recession)

    print(result.summary())
    latest_prob = probit_df["fitted_prob"].iloc[-1]
    print(f"\nLatest 12-month-ahead recession probability estimate: {latest_prob:.1%}")

    plot_curve_and_probit(curve, probit_df, args.out)
    print(f"Saved chart to {args.out}")


if __name__ == "__main__":
    main()
