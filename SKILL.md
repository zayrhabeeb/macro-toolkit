---
name: macro-toolkit
description: >
  Macro economics analysis toolkit for economists and data scientists. Use when the user wants a GDP/CPI/unemployment/PMI macro nowcasting dashboard or "state of the economy" summary; a Treasury yield curve chart, 10y-2y or 10y-3m spread, or recession-probability probit model; CPI/PCE inflation analysis (core vs headline, category-contribution waterfall, YoY vs annualized MoM, trimmed-mean or median CPI); cross-country comparisons of GDP (PPP-adjusted), GDP per capita, or debt-to-GDP across multiple countries; or an event study around a Fed (FOMC) announcement estimating the policy "surprise" and market impact on stocks/bonds/gold. Triggers include: nowcasting, recession risk, yield curve inversion, inflation breakdown, cross-country GDP, debt-to-GDP, Fed announcement reaction, monetary policy surprise. Use /macro nowcasting | yield-curve | inflation | cross-country | event-study, or just describe your task and Claude will route automatically.
---

# Macro Toolkit

A unified macro-economics analysis suite. One skill, five sub-analyses, all sharing
the same data-fetching and charting layer in `core/`.

## Sub-commands

| Command | What it does | Script |
|---|---|---|
| `/macro nowcasting` | GDP, CPI, unemployment, and 10y-2y yield-curve dashboard with a templated "state of the economy" summary | `skills/nowcasting.py` |
| `/macro yield-curve` | Treasury par yield curve over time, spread calculations, NY-Fed-style probit recession-probability model | `skills/yield_curve.py` |
| `/macro inflation` | Core vs. headline CPI/PCE, category-contribution waterfall chart, YoY vs. annualized MoM, trimmed-mean/median CPI | `skills/inflation.py` |
| `/macro cross-country` | World Bank/IMF multi-country indexed charts (PPP-adjusted GDP, debt-to-GDP) | `skills/cross_country.py` |
| `/macro event-study` | Asset-price reaction around a Fed announcement date; estimates policy "surprise" and market impact | `skills/event_study.py` |

## Routing Logic

1. If the user's message starts with `/macro <subcommand>`, run that sub-command directly.
2. Otherwise, match the user's intent against the trigger phrases below and pick the
   single best-fitting sub-command. If genuinely ambiguous (e.g. "how's the economy
   doing and is a recession coming?"), it's fine to run more than one script and
   present both outputs.
3. Always run the corresponding Python script with the `Bash` tool rather than
   hand-writing the analysis — the scripts already encode the correct FRED/World
   Bank series IDs, house chart style, and recession shading.
4. Pass `--mock` only if the user has no API keys configured and explicitly wants a
   demo / dry run; otherwise use live data.

| User says things like... | Route to |
|---|---|
| "state of the economy", "nowcast GDP", "dashboard of GDP/CPI/unemployment", "PMI and growth check" | `/macro nowcasting` |
| "yield curve", "is the curve inverted", "10y-2y spread", "recession probability", "Treasury rates" | `/macro yield-curve` |
| "inflation breakdown", "core vs headline CPI", "PCE inflation", "what's driving inflation", "trimmed-mean CPI" | `/macro inflation` |
| "compare GDP across countries", "debt-to-GDP for G7", "PPP-adjusted GDP", "how does X compare to Y economically" | `/macro cross-country` |
| "what happened after the Fed meeting", "FOMC reaction", "rate decision market impact", "policy surprise" | `/macro event-study` |

## /macro nowcasting

```bash
python skills/nowcasting.py --out examples/nowcasting_output.png
```

Fetches GDPC1, CPIAUCSL, UNRATE, DGS10, DGS2 from FRED. Prints a templated
"state of the economy" summary (latest GDP YoY, CPI YoY, unemployment rate, and
whether the 10y-2y spread is inverted) and saves a 2x2 dashboard chart with
recession shading.

## /macro yield-curve

```bash
python skills/yield_curve.py --out examples/yield_curve_output.png
```

Fetches the Treasury curve (3m, 1y, 2y, 5y, 10y, 30y) from FRED, plots today's
curve against 1-year-ago and 5-years-ago snapshots, computes the 10y-2y spread,
and fits an Estrella-Mishkin-style probit model — `P(recession in 12mo) =
Phi(alpha + beta * spread_t)` — printing the latest estimated recession
probability.

## /macro inflation

```bash
python skills/inflation.py --out examples/inflation_waterfall.png
```

Fetches CPIAUCSL, CPILFESL, PCEPI, PCEPILFE plus Cleveland Fed trimmed-mean and
median CPI. Charts headline vs. core (CPI and PCE) YoY, underlying-inflation
measures, and a stylized category-contribution waterfall (shelter, food,
energy, transportation, medical care, all other).

## /macro cross-country

```bash
python skills/cross_country.py --countries USA,DEU,JPN,CHN --out examples/cross_country_output.png
```

Fetches World Bank indicators `NY.GDP.PCAP.PP.KD` (GDP per capita, PPP) and
`GC.DOD.TOTL.GD.ZS` (debt-to-GDP) for the given ISO3 country codes, indexes GDP
per capita to 100 at the first available year, and charts both series side by
side. No API key required.

## /macro event-study

```bash
python skills/event_study.py --date 2024-09-18 --out examples/event_study_output.png
```

Given a Fed announcement date, pulls SPY/TLT/GLD prices (via `yfinance`) over a
default `[-2, +2]` trading-day window, computes cumulative returns relative to
the announcement day, and reports a simple policy-surprise proxy (signed TLT
day-0 return) alongside the equity reaction (SPY day-0 return).

## API Keys & Setup

| API | Key required? | Where to get one |
|---|---|---|
| FRED | Yes (free) | https://fred.stlouisfed.org/docs/api/api_key.html — set `FRED_API_KEY` |
| World Bank | No | — |
| Treasury Fiscal Data | No | — |
| Yahoo Finance (`yfinance`) | No | — |

Set `FRED_API_KEY` as an environment variable before running `nowcasting`,
`yield-curve`, or `inflation`:

```bash
export FRED_API_KEY=your_key_here       # macOS/Linux
setx FRED_API_KEY "your_key_here"       # Windows
```

If no key is set and the user wants a demo, run any script with `--mock` to use
synthetic data instead of live API calls.

## Dependencies

See `requirements.txt`: `pandas`, `numpy`, `matplotlib`, `requests`,
`statsmodels`, `yfinance`, `pyarrow`. Install with:

```bash
pip install -r requirements.txt
```
