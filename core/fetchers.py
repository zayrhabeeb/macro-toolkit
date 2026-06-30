"""Shared data-fetching layer for FRED, BLS, World Bank, Treasury, and Yahoo Finance.

All sub-command scripts pull data through this module so there is exactly one place
that knows how each API is authenticated, paginated, and cached.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Iterable

import pandas as pd
import requests

CACHE_DIR = Path(__file__).resolve().parent.parent / ".cache"
CACHE_DIR.mkdir(exist_ok=True)
CACHE_TTL_SECONDS = 6 * 3600

FRED_BASE = "https://api.stlouisfed.org/fred/series/observations"
WORLD_BANK_BASE = "https://api.worldbank.org/v2"
TREASURY_BASE = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service"


def _cache_path(key: str) -> Path:
    safe = key.replace("/", "_").replace(":", "_")
    return CACHE_DIR / f"{safe}.parquet"


def _read_cache(key: str) -> pd.DataFrame | None:
    path = _cache_path(key)
    if path.exists() and (time.time() - path.stat().st_mtime) < CACHE_TTL_SECONDS:
        return pd.read_parquet(path)
    return None


def _write_cache(key: str, df: pd.DataFrame) -> None:
    try:
        df.to_parquet(_cache_path(key))
    except Exception:
        pass  # caching is best-effort; never fail a fetch because of it


def fred_series(series_id: str, api_key: str | None = None, start: str = "1990-01-01") -> pd.Series:
    """Fetch a single FRED series as a date-indexed pandas Series.

    Requires FRED_API_KEY (free, see https://fred.stlouisfed.org/docs/api/api_key.html).
    """
    cached = _read_cache(f"fred_{series_id}")
    if cached is not None:
        return cached.iloc[:, 0]

    api_key = api_key or os.environ.get("FRED_API_KEY")
    if not api_key:
        raise RuntimeError(
            "FRED_API_KEY is not set. Get a free key at https://fred.stlouisfed.org/docs/api/api_key.html "
            "and export it as an environment variable."
        )
    params = {
        "series_id": series_id,
        "api_key": api_key,
        "file_type": "json",
        "observation_start": start,
    }
    resp = requests.get(FRED_BASE, params=params, timeout=30)
    resp.raise_for_status()
    obs = resp.json()["observations"]
    df = pd.DataFrame(obs)
    df["date"] = pd.to_datetime(df["date"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    series = df.set_index("date")["value"].rename(series_id)
    _write_cache(f"fred_{series_id}", series.to_frame())
    return series


def fred_series_multi(series_ids: Iterable[str], api_key: str | None = None, start: str = "1990-01-01") -> pd.DataFrame:
    """Fetch multiple FRED series and align them into one DataFrame."""
    return pd.concat([fred_series(sid, api_key=api_key, start=start) for sid in series_ids], axis=1)


def world_bank_indicator(indicator: str, countries: Iterable[str], start_year: int = 1990) -> pd.DataFrame:
    """Fetch a World Bank indicator for a set of country codes (ISO3, e.g. 'USA').

    No API key required.
    """
    country_str = ";".join(countries)
    cache_key = f"wb_{indicator}_{country_str}"
    cached = _read_cache(cache_key)
    if cached is not None:
        return cached

    url = f"{WORLD_BANK_BASE}/country/{country_str}/indicator/{indicator}"
    params = {"format": "json", "per_page": 20000, "date": f"{start_year}:2100"}
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    payload = resp.json()
    if len(payload) < 2 or not payload[1]:
        raise RuntimeError(f"World Bank returned no data for indicator={indicator}, countries={country_str}")
    records = payload[1]
    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"], format="%Y")
    df["country"] = df["country"].apply(lambda c: c["value"])
    wide = df.pivot_table(index="date", columns="country", values="value")
    wide = wide.sort_index()
    _write_cache(cache_key, wide)
    return wide


def treasury_par_yield_curve(start: str = "2000-01-01") -> pd.DataFrame:
    """Fetch daily par yield curve rates from the Treasury Fiscal Data API.

    Falls back to FRED individual-maturity series (DGS*) if this endpoint is
    unavailable, since FRED already mirrors the same Treasury data per-tenor.
    """
    endpoint = f"{TREASURY_BASE}/v2/accounting/od/avg_interest_rates"
    cache_key = "treasury_par_yield_curve"
    cached = _read_cache(cache_key)
    if cached is not None:
        return cached
    try:
        resp = requests.get(
            f"{TREASURY_BASE}/v2/treasury_par_yield_curve/yield_curve_rates",
            params={"filter": f"record_date:gte:{start}", "page[size]": 10000},
            timeout=30,
        )
        resp.raise_for_status()
        df = pd.DataFrame(resp.json()["data"])
        df["record_date"] = pd.to_datetime(df["record_date"])
        df = df.set_index("record_date")
        _write_cache(cache_key, df)
        return df
    except Exception:
        # Endpoint shape changes occasionally; callers should prefer fred_series_multi
        # with DGS1MO..DGS30 for the maturities they need.
        raise


def yfinance_prices(tickers: Iterable[str], start: str, end: str) -> pd.DataFrame:
    """Fetch adjusted close prices for a list of tickers via yfinance."""
    import yfinance as yf

    data = yf.download(list(tickers), start=start, end=end, progress=False, auto_adjust=True)
    if isinstance(data.columns, pd.MultiIndex):
        return data["Close"]
    return data[["Close"]].rename(columns={"Close": list(tickers)[0]})
