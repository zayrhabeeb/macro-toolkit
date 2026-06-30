# macro-toolkit

A unified macro-economics analysis suite, packaged as a [Claude Skill](https://www.anthropic.com/news/skills) for economists and data scientists. Ask Claude a question in plain English ("is the yield curve inverted?", "break down what's driving inflation") and it pulls live data, runs the right analysis, and hands back a publication-quality chart and summary.

Built by [zayrhabeeb](https://github.com/zayrhabeeb).

## What's a Claude Skill?

A [Claude Skill](https://www.anthropic.com/news/skills) is a folder of instructions and code that teaches Claude how to do a specific job well — in this case, macro-economic analysis. When the skill is installed, Claude reads `SKILL.md` to learn what the skill can do and which scripts to run, then executes those scripts itself when you ask a relevant question. You don't need to know Python to use this — Claude runs it for you.

## Installation

1. Download or clone this repository.
2. In Claude (claude.ai or Claude Code), go to **Settings → Capabilities → Skills**.
3. Upload the `macro-toolkit` folder (or just `SKILL.md` plus the `core/` and `skills/` directories, depending on your client's upload flow).
4. Install Python dependencies so Claude can actually run the scripts:

   ```bash
   pip install -r requirements.txt
   ```

5. Get a free FRED API key (used for GDP, CPI, unemployment, and Treasury data) at <https://fred.stlouisfed.org/docs/api/api_key.html>, then set it as an environment variable:

   ```bash
   export FRED_API_KEY=your_key_here       # macOS/Linux
   setx FRED_API_KEY "your_key_here"       # Windows
   ```

   World Bank, Treasury Fiscal Data, and Yahoo Finance (`yfinance`) calls don't require a key.

That's it — ask Claude a macro question and it will route to the right analysis automatically.

## Sub-commands

You can type a slash command directly, or just describe what you want in plain language — Claude reads the routing table in `SKILL.md` and picks the right one.

### `/macro nowcasting`

GDP, CPI, unemployment, and 10y-2y yield-curve dashboard, plus a templated "state of the economy" summary. Flags an inverted yield curve.

```bash
python skills/nowcasting.py
```

![Nowcasting dashboard](examples/nowcasting_output.png)

### `/macro yield-curve`

Treasury par yield curve over time, spread calculations, and an Estrella-Mishkin-style probit model (à la the NY Fed) estimating 12-month-ahead recession probability from the 10y-2y spread.

```bash
python skills/yield_curve.py
```

![Yield curve and recession probability](examples/yield_curve_output.png)

### `/macro inflation`

Core vs. headline CPI/PCE, a category-contribution waterfall chart, YoY vs. annualized MoM, and trimmed-mean/median CPI from the Cleveland Fed.

```bash
python skills/inflation.py
```

![Inflation dashboard](examples/inflation_waterfall.png)

### `/macro cross-country`

World Bank multi-country indexed charts — PPP-adjusted GDP per capita and debt-to-GDP — for any set of ISO3 country codes.

```bash
python skills/cross_country.py --countries USA,DEU,JPN,CHN
```

![Cross-country comparison](examples/cross_country_output.png)

### `/macro event-study`

Given a Fed (FOMC) announcement date, pulls SPY/TLT/GLD prices around the event window and estimates the policy "surprise" and market impact.

```bash
python skills/event_study.py --date 2024-09-18
```

![Event study](examples/event_study_output.png)

## Repository structure

```
macro-toolkit/
├── SKILL.md                  # skill entry point: routing table + instructions for Claude
├── core/                     # shared data-fetching and charting layer
│   ├── fetchers.py           # FRED / BLS / World Bank / Treasury / Yahoo Finance calls
│   ├── chart_style.py        # house chart style (recession shading, palette, fonts)
│   └── utils.py               # date parsing, indexing, YoY/MoM math
├── skills/                   # one script per sub-command, all built on core/
│   ├── nowcasting.py
│   ├── yield_curve.py
│   ├── inflation.py
│   ├── cross_country.py
│   └── event_study.py
├── references/                # API series IDs and methodology notes
│   ├── api_sources.md
│   └── methodology.md
├── examples/                  # sample output charts (shown above)
├── tests/
│   └── test_cases.json        # natural-language prompts for verifying routing
├── requirements.txt
├── LICENSE                    # MIT
└── .gitignore
```

## Running without API keys

Every script accepts `--mock`, which substitutes synthetic data for live API
calls — useful for a quick demo or for testing chart formatting without
network access:

```bash
python skills/nowcasting.py --mock
```

## Methodology & data sources

See [`references/methodology.md`](references/methodology.md) for notes on the
probit recession model, trimmed-mean CPI, the inflation waterfall, and the
event-study window choice, and [`references/api_sources.md`](references/api_sources.md)
for every FRED series ID / World Bank indicator code used, plus a guide for
adding new ones.

## License

MIT — see [LICENSE](LICENSE).
