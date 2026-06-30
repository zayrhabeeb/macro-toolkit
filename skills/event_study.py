"""/macro event-study

Given a Fed announcement date, pulls asset prices around the event window,
estimates the size of the "surprise" via the move in short-rate-sensitive
assets, and charts cumulative returns for SPY/TLT/GLD around the event.

Usage:
    python skills/event_study.py --date 2024-09-18 [--out examples/event_study_output.png] [--mock]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from core import chart_style as cs
from core.fetchers import yfinance_prices
from core.utils import parse_date

DEFAULT_TICKERS = ["SPY", "TLT", "GLD"]
DEFAULT_WINDOW = (-2, 2)  # trading days relative to announcement


def _mock_prices(event_date: pd.Timestamp, tickers: list[str], window: tuple[int, int]) -> pd.DataFrame:
    pad = 10
    days = pd.bdate_range(event_date - pd.Timedelta(days=pad * 2), event_date + pd.Timedelta(days=pad * 2))
    rng = np.random.default_rng(9)
    df = pd.DataFrame(index=days)
    shock_idx = days.get_indexer([event_date], method="nearest")[0]
    for i, t in enumerate(tickers):
        drift = rng.normal(0, 0.002, len(days))
        shock = rng.normal(0, 0.01) if t == "SPY" else rng.normal(0, 0.015)
        drift[shock_idx] += shock
        price = 100 * (1 + pd.Series(drift)).cumprod()
        df[t] = price.values
    return df


def fetch_event_window(event_date: str, tickers: list[str] = DEFAULT_TICKERS, window: tuple[int, int] = DEFAULT_WINDOW, mock: bool = False) -> pd.DataFrame:
    ts = parse_date(event_date)
    pad_days = max(abs(window[0]), abs(window[1])) + 10
    start = (ts - pd.Timedelta(days=pad_days * 2)).strftime("%Y-%m-%d")
    end = (ts + pd.Timedelta(days=pad_days * 2)).strftime("%Y-%m-%d")
    if mock:
        return _mock_prices(ts, tickers, window)
    return yfinance_prices(tickers, start=start, end=end)


def compute_event_returns(prices: pd.DataFrame, event_date: str, window: tuple[int, int] = DEFAULT_WINDOW) -> pd.DataFrame:
    """Return cumulative returns indexed by trading-day offset from the event, t=0 at announcement."""
    ts = parse_date(event_date)
    trading_days = prices.index
    nearest_pos = trading_days.get_indexer([ts], method="nearest")[0]
    lo = max(0, nearest_pos + window[0])
    hi = min(len(trading_days) - 1, nearest_pos + window[1])
    window_prices = prices.iloc[lo:hi + 1]
    base = window_prices.iloc[(nearest_pos - lo)]  # price at t=0
    cum_returns = (window_prices / base - 1) * 100
    offsets = np.arange(lo, hi + 1) - nearest_pos
    cum_returns.index = offsets
    return cum_returns


def estimate_surprise(prices: pd.DataFrame, event_date: str) -> dict[str, float]:
    """Crude policy-surprise proxy: the single-day (t-1 -> t0) return on TLT
    (rate-sensitive) and SPY around the announcement, signed so a positive
    number means a hawkish (yields-up, bond-price-down) surprise.
    """
    ts = parse_date(event_date)
    nearest_pos = prices.index.get_indexer([ts], method="nearest")[0]
    if nearest_pos == 0:
        return {}
    day0_return = (prices.iloc[nearest_pos] / prices.iloc[nearest_pos - 1] - 1) * 100

    surprise = {}
    if "TLT" in day0_return:
        surprise["rate_surprise_proxy (TLT 1-day return, %, sign-flipped)"] = -day0_return["TLT"]
    if "SPY" in day0_return:
        surprise["equity_reaction (SPY 1-day return, %)"] = day0_return["SPY"]
    return surprise


def plot_event_study(event_returns: pd.DataFrame, event_date: str, out_path: str) -> None:
    fig, ax = cs.new_figure(figsize=(10, 6))
    colors = cs.LINE_COLORS
    for i, col in enumerate(event_returns.columns):
        ax.plot(event_returns.index, event_returns[col], marker="o", color=colors[i % len(colors)], label=col)
    ax.axvline(0, color="black", linewidth=1, linestyle="--")
    ax.axhline(0, color=cs.PALETTE["grid"], linewidth=0.8)
    ax.set_xlabel("Trading days relative to announcement")
    ax.set_ylabel("Cumulative return (%)")
    ax.set_title(f"Event Study: {event_date} Fed Announcement\n(dashed line = announcement day)")
    ax.legend()

    cs.add_footnote(fig, source="Yahoo Finance (yfinance)", note=f"Window: [{event_returns.index.min()}, {event_returns.index.max()}] trading days")
    cs.save_chart(fig, out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fed announcement event study")
    parser.add_argument("--date", required=True, help="Announcement date, e.g. 2024-09-18")
    parser.add_argument("--tickers", default=",".join(DEFAULT_TICKERS))
    parser.add_argument("--window", default="-2,2", help="Trading-day window relative to announcement, e.g. -2,2")
    parser.add_argument("--out", default="examples/event_study_output.png")
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()

    tickers = [t.strip().upper() for t in args.tickers.split(",")]
    window = tuple(int(x) for x in args.window.split(","))

    prices = fetch_event_window(args.date, tickers=tickers, window=window, mock=args.mock)
    event_returns = compute_event_returns(prices, args.date, window=window)
    surprise = estimate_surprise(prices, args.date)

    print(f"Event window cumulative returns (%% relative to t=0) for {args.date}:")
    print(event_returns.round(2))
    print("\nPolicy surprise / market impact estimate:")
    for k, v in surprise.items():
        print(f"  {k}: {v:+.2f}")

    plot_event_study(event_returns, args.date, args.out)
    print(f"\nSaved chart to {args.out}")


if __name__ == "__main__":
    main()
