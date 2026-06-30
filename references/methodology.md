# Methodology Notes

Brief notes on the modeling and statistical choices baked into each sub-command,
so results can be interpreted (and critiqued) correctly.

## Recession-probability probit (`/macro yield-curve`)

Follows the Estrella-Mishkin specification popularized by the New York Fed's
recession-probability model:

```
P(recession_{t+12} = 1) = Phi(alpha + beta * spread_t)
```

- `spread_t` is the 10-year minus 2-year Treasury yield, resampled to monthly
  (mean of daily observations within the month).
- `recession_{t+12}` is the NBER-based recession indicator (FRED `USREC`)
  twelve months ahead of `t`.
- `Phi` is the standard normal CDF; the model is estimated via maximum
  likelihood (`statsmodels.api.Probit`).
- This is a single-predictor model for transparency and interpretability, in
  line with the original Estrella-Mishkin / NY Fed approach. It is **not** a
  full macro forecasting model — a negative spread historically precedes most
  but not all US recessions, and the model says nothing about timing within
  the 12-month window or about non-recession growth slowdowns.
- The NY Fed itself uses 10y-3m (not 10y-2y) in its published series; this
  toolkit defaults to 10y-2y because it's the more commonly cited spread in
  financial media, but `fetch_curve()` returns both tenors so either can be
  used.

## Trimmed-mean / median CPI (`/macro inflation`)

Sourced from the Federal Reserve Bank of Cleveland rather than computed
locally. The 16% trimmed-mean CPI excludes the most extreme 8% of
price-change components on each tail before averaging; median CPI takes the
single component at the 50th percentile of weighted price changes. Both are
designed to filter out transitory relative-price shocks (e.g. energy spikes)
that distort headline and even core CPI in a given month.

## Category-contribution waterfall (`/macro inflation`)

The waterfall chart in `/macro inflation` is a **stylized illustration**, not
an official BLS contribution table. It distributes the latest headline YoY CPI
figure across six broad categories using approximate BLS relative-importance
weights and a randomized-but-seeded shock pattern, purely to demonstrate the
waterfall visualization. See `references/api_sources.md` for how to wire in
real BLS category-level series for an accurate decomposition.

## Event study (`/macro event-study`)

- Event window defaults to `[-2, +2]` trading days around the announcement
  date, a standard short-window choice for monetary-policy event studies that
  balances capturing the full market reaction against contamination from
  unrelated news.
- Returns are cumulative simple returns relative to the closing price on the
  announcement day (`t=0`), not log returns, for ease of interpretation as
  "percent move since the meeting."
- The "policy surprise" proxy is intentionally simple: the sign-flipped day-0
  return on TLT (long-duration Treasuries), since a hawkish surprise
  (yields rising) pushes long-bond prices down. This is a heuristic stand-in
  for the rigorous surprise measures in the literature (e.g. Kuttner 2001's
  fed-funds-futures-based surprise, or Nakamura-Steinsson 2018's
  high-frequency multi-asset factor) — it is meant to give a directional read,
  not a publication-grade surprise estimate.

## Indexing convention (`/macro cross-country`)

GDP-per-capita series are indexed to 100 at each country's first available
observation year (`core/utils.py::index_to_base`) rather than a common
calendar year, so the chart reads as "cumulative growth since data start" per
country. If countries have different data-start years, be explicit about that
when comparing — it is not a calendar-aligned index by default.
