# API Sources

Reference list of every external series/indicator each sub-command pulls, plus a
short guide for adding new ones.

## FRED (Federal Reserve Economic Data)

Free key: https://fred.stlouisfed.org/docs/api/api_key.html — set as `FRED_API_KEY`.

| Series ID | Description | Used by |
|---|---|---|
| `GDP` | Nominal GDP, quarterly, SAAR | (available, not used by default) |
| `GDPC1` | Real GDP, quarterly, SAAR, chained dollars | nowcasting |
| `CPIAUCSL` | CPI-U, all items, headline | nowcasting, inflation |
| `CPILFESL` | CPI-U, all items less food & energy ("core") | inflation |
| `PCEPI` | PCE price index, headline | inflation |
| `PCEPILFE` | PCE price index, core (Fed's preferred gauge) | inflation |
| `UNRATE` | Civilian unemployment rate | nowcasting |
| `DGS3MO`, `DGS1`, `DGS2`, `DGS5`, `DGS10`, `DGS30` | Constant-maturity Treasury yields | yield-curve, nowcasting |
| `FEDFUNDS` | Effective federal funds rate | (available, not used by default) |
| `USREC` | NBER-based recession indicator (monthly, 0/1) | yield-curve (probit target) |
| `TRMMEANCPIM158SFRBCLE` | Cleveland Fed 16% trimmed-mean CPI, annualized MoM | inflation |
| `MEDCPIM158SFRBCLE` | Cleveland Fed median CPI, annualized MoM | inflation |

To add a new FRED series: find its series ID on https://fred.stlouisfed.org/,
add it to the relevant `SERIES`/`HEADLINE_CORE`/`ALT_MEASURES` dict at the top of
the corresponding script in `skills/`, and it will be pulled through
`core/fetchers.py::fred_series` automatically (with caching).

## BLS (Bureau of Labor Statistics)

Not currently wired into a fetcher (the inflation waterfall uses a stylized
category decomposition rather than official BLS contribution tables). To pull
true category-level CPI contributions:

1. Find the relevant CPI table/series ID at https://www.bls.gov/cpi/tables/ or
   via the BLS API (https://www.bls.gov/developers/), e.g. `CUSR0000SAH1` for
   shelter.
2. Add a `bls_series()` fetcher to `core/fetchers.py` following the same
   cache-then-fetch pattern as `fred_series()`. The BLS API v2 endpoint is
   `https://api.bls.gov/publicAPI/v2/timeseries/data/`; a free registration key
   raises the daily query limit but is not required for low-volume use.
3. Replace `category_contribution_waterfall()` in `skills/inflation.py` with the
   real relative-importance-weighted contributions.

## World Bank

No API key required. Indicator catalog: https://data.worldbank.org/indicator.

| Indicator code | Description | Used by |
|---|---|---|
| `NY.GDP.PCAP.PP.KD` | GDP per capita, PPP (constant 2017 international $) | cross-country |
| `GC.DOD.TOTL.GD.ZS` | Central government debt, total (% of GDP) | cross-country |

To add a new indicator, find its code on the World Bank data catalog and add it
to `INDICATORS` in `skills/cross_country.py` — `core/fetchers.py::world_bank_indicator`
handles the request/pivot for any code.

## Treasury (Fiscal Data API)

No API key required. `core/fetchers.py::treasury_par_yield_curve` hits
`https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/treasury_par_yield_curve/yield_curve_rates`.
In practice `skills/yield_curve.py` defaults to pulling individual-maturity FRED
series (`DGS3MO`...`DGS30`) instead, since FRED mirrors the same underlying
Treasury data per-tenor and is simpler to align with other FRED series.

## Yahoo Finance (yfinance)

No API key required (uses the unofficial `yfinance` package). Default tickers
for `/macro event-study`: `SPY` (equities), `TLT` (long-duration Treasuries),
`GLD` (gold). Any ticker `yfinance` supports can be passed via `--tickers`.
