"""Shared helpers for date parsing, indexing, and growth-rate math used across all
macro-toolkit sub-commands."""

from __future__ import annotations

import datetime as dt
from typing import Optional

import pandas as pd


def parse_date(value: str | dt.date | dt.datetime | None) -> Optional[pd.Timestamp]:
    """Parse a flexible date string ('2024-01-01', '2024-01', 'Q1 2024') into a Timestamp."""
    if value is None:
        return None
    if isinstance(value, (pd.Timestamp, dt.date, dt.datetime)):
        return pd.Timestamp(value)
    value = value.strip()
    if value[:1].upper() == "Q" or " Q" in value.upper():
        return pd.Period(value.upper().replace(" ", "")).to_timestamp()
    return pd.Timestamp(value)


def to_yoy(series: pd.Series, periods_per_year: int) -> pd.Series:
    """Year-over-year percent change for a series with a fixed observation frequency."""
    return series.pct_change(periods=periods_per_year) * 100


def to_annualized_mom(series: pd.Series, periods_per_year: int = 12) -> pd.Series:
    """Annualize a month-over-month percent change (compounding, not simple multiply)."""
    mom = series.pct_change()
    return ((1 + mom) ** periods_per_year - 1) * 100


def index_to_base(series: pd.Series, base_date: str | dt.date | None = None, base_value: float = 100.0) -> pd.Series:
    """Rebase a level series to `base_value` at `base_date` (defaults to first observation)."""
    series = series.dropna()
    if base_date is None:
        anchor = series.iloc[0]
    else:
        anchor = series.loc[series.index.asof(parse_date(base_date))]
    return series / anchor * base_value


def infer_recession_periods(unrate: pd.Series | None = None, nber_dates: list[tuple[str, str]] | None = None) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Return a list of (start, end) tuples for US recession shading.

    Uses the supplied NBER reference dates if given, otherwise falls back to a
    short hard-coded list of post-1990 NBER recessions (good enough for chart
    shading without requiring a network call).
    """
    if nber_dates:
        return [(parse_date(s), parse_date(e)) for s, e in nber_dates]
    default = [
        ("1990-07-01", "1991-03-01"),
        ("2001-03-01", "2001-11-01"),
        ("2007-12-01", "2009-06-01"),
        ("2020-02-01", "2020-04-01"),
    ]
    return [(parse_date(s), parse_date(e)) for s, e in default]


def latest_value(series: pd.Series) -> tuple[pd.Timestamp, float]:
    """Return (date, value) of the most recent non-null observation."""
    series = series.dropna()
    return series.index[-1], float(series.iloc[-1])


def safe_pct(numerator: float, denominator: float) -> float | None:
    """Division that returns None instead of raising/inf on a zero denominator."""
    if denominator in (0, None) or pd.isna(denominator):
        return None
    return numerator / denominator * 100
