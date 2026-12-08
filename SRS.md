# PSX Analysis Bot — Software Requirements Specification

Dec 4, 2026 · @Ahab · Version 1.0 (draft)

## 1. Introduction

The PSX Analysis Bot is a signals-only tool. Each trading day it rates stocks listed on the Pakistan Stock Exchange BUY, HOLD or SELL, separately for a short-term horizon (days to weeks) and a long-term horizon (months or more). It never places orders; the user does that.

### 1.1 Purpose

This document states what the bot must do and the limits it must work within. It is the reference for building the bot, testing it and judging whether version 1.0 is done.

### 1.2 Scope

In scope for v1.0:

- Daily price data for a configurable watchlist of PSX stocks
- Technical indicators and a machine-learning (ML) model that predicts short-term direction
- News collection and sentiment scoring per company and for the market as a whole
- Global and Pakistani economic factors (oil, USD/PKR, global markets, the State Bank of Pakistan (SBP) policy rate, inflation)
- Basic fundamentals (P/E, dividend yield, ROE) for the long-term view
- Combined signals with confidence, stop-loss, target and position size
- A backtest, a log of every signal, and daily reports

Out of scope for v1.0: placing orders through a broker, intraday or tick-level trading, derivatives, a mobile app, and serving more than one user.

### 1.3 Definitions

| Term | Meaning |
| --- | --- |
| PSX | Pakistan Stock Exchange |
| KSE-100 | PSX's benchmark index of 100 companies |
| OHLCV | Open, high, low, close and volume for one trading day |
| ATR | Average True Range: a measure of how much a stock's price usually moves in a day |
| Signal | A BUY, HOLD or SELL call for one stock and horizon, with a score from -1 to +1 and the reasons behind it |
| Short term | A holding period of about 5 to 20 trading days |
| Long term | A holding period of 3 months or more |
| Paper trade | A simulated trade with no real money |
| LLM | Large language model, here Claude, used optionally to score news |

### 1.4 References

- [psxdata Python library](https://psxdata.readthedocs.io/), the free source of PSX price history
- [PSX data services and licensed vendors](https://www.psx.com.pk/psx/product-and-services/data-services-vending)
- The companion Preliminary Design Review (PDR) document, which describes how these requirements are met

## 2. Overall description

The bot is a standalone Python program the user runs on their own computer once a day after the PSX close. It reads data from free public sources and writes its reports to a local folder.

### 2.1 Users and roles

| Role | Who | What they do |
| --- | --- | --- |
| Trader | The project owner | Reads the signals, places trades with their broker, updates the manual economic inputs, sets risk limits |
| Developer | The project owner, working with Claude Code | Builds, tests and maintains the code |
| Bot | The software | Collects data, analyses it, writes signals and reports, logs results |

### 2.2 Operating environment

- Python 3.11 or later (needed by the psxdata library)
- Windows, macOS or Linux, run from a terminal or on a daily schedule (cron or Windows Task Scheduler)
- Internet access to dps.psx.com.pk, Yahoo Finance and news websites
- Optional: an Anthropic API key for scoring news with Claude

### 2.3 Constraints

- **No official PSX API.** PSX does not publish a documented developer API, so free price data comes from libraries that read the PSX data portal. Those libraries can break when PSX changes its site.
- **Data licensing.** Redistributing PSX data needs a licence from PSX. The bot is for personal use only.
- **Signals only.** The bot must not hold broker passwords or place orders.
- **Regulation.** If the signals are ever shared or sold to other people, rules from the Securities and Exchange Commission of Pakistan (SECP) on investment advice and research may apply. They must be checked first.
- **Market hours.** Analysis runs on end-of-day data. The PSX timetable, including the shorter Friday session, decides when the daily run happens.

### 2.4 Assumptions

- The watchlist holds liquid stocks, mostly from the KSE-100, with enough daily volume for indicators to mean something.
- The user updates the SBP policy rate, inflation and IMF programme status in the config file when they change.
- Price history covers at least 250 trading days per stock, enough for a 200-day moving average and model training.
- Stock prediction is uncertain. The bot's job is to apply rules consistently, not to guarantee returns.

## 3. Functional requirements

Priority: **M** = must have for v1.0, **S** = should have, **C** = could have later.

### 3.1 Data collection (DATA)

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-DATA-01 | Download daily OHLCV history for every stock on the watchlist, at least the number of days set in config | M |
| FR-DATA-02 | Use a local CSV file for a stock instead, when one exists in data/csv | M |
| FR-DATA-03 | Drop rows the data source marks as anomalies, remove duplicate dates and sort by date | M |
| FR-DATA-04 | Cache downloaded data so a rerun on the same day does not download it again | S |
| FR-DATA-05 | Create synthetic price data in demo mode, so the whole pipeline can be tested offline | M |
| FR-DATA-06 | Download KSE-100 index history to use as the market benchmark | S |

### 3.2 Technical analysis (TECH)

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-TECH-01 | Calculate SMA 20/50/200, EMA 12/26, MACD, RSI 14, Bollinger Bands, ATR 14, volume ratio and 52-week high/low distance | M |
| FR-TECH-02 | Produce a short-term technical score from -1 to +1 from trend, momentum, overbought/oversold and volume | M |
| FR-TECH-03 | Produce a long-term trend score from the 200-day average, golden or death crosses and 6- and 12-month momentum | M |
| FR-TECH-04 | Give a plain-language reason for every part of each score | M |
| FR-TECH-05 | Estimate the buying and selling share of traded volume per stock from daily price and volume, shown as an estimate | S |

### 3.3 Machine-learning prediction (ML)

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-ML-01 | Train a classifier that predicts whether a stock's 5-day forward return will beat trading costs | M |
| FR-ML-02 | Train on all watchlist stocks together, using normalised features | S |
| FR-ML-03 | Measure accuracy with walk-forward testing only (no testing on data the model has seen) and compare it with a naive baseline | M |
| FR-ML-04 | Give the model zero weight when it does not beat the baseline by at least 2 percentage points, and say so in the report | M |
| FR-ML-05 | Retrain at most once a week, and save the trained model with its date | S |

### 3.4 News and sentiment (NEWS)

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-NEWS-01 | Collect headlines from the configured RSS feeds and Google News for each company's keywords | M |
| FR-NEWS-02 | Tag each headline as about a company, a sector or the whole market | M |
| FR-NEWS-03 | Score sentiment from -1 to +1 with a built-in finance keyword list | M |
| FR-NEWS-04 | When an API key is set, score headlines with Claude instead, returning structured JSON | S |
| FR-NEWS-05 | Weight recent headlines more heavily (half-life of 3 days) and ignore anything older than the lookback window | M |
| FR-NEWS-06 | Show the 3 headlines with the most impact for each stock in the report | M |

### 3.5 Economic and global factors (MACRO)

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-MACRO-01 | Download 20-day changes for Brent crude, USD/PKR, S&P 500, gold and the US Dollar Index | M |
| FR-MACRO-02 | Read the SBP policy rate, rate trend, inflation and IMF status from config | M |
| FR-MACRO-03 | Turn these into a market-wide score and a score per sector, using the sector sensitivity table in config | M |
| FR-MACRO-04 | Fall back to a score of 0, with a warning, when global data cannot be downloaded | M |

### 3.6 Fundamentals (FUND)

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-FUND-01 | Read P/E, dividend yield and ROE from the PSX screener when available | S |
| FR-FUND-02 | Use values the user enters in config when they are set, ahead of downloaded ones | M |
| FR-FUND-03 | Score fundamentals from -1 to +1. When none are available, leave the factor out and share its weight among the others | M |

### 3.7 Signals and risk (SIG)

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-SIG-01 | Combine factor scores with the weights in config into one short-term and one long-term score per stock | M |
| FR-SIG-02 | Call BUY above the buy threshold, SELL below the sell threshold, and HOLD in between | M |
| FR-SIG-03 | Rate confidence High, Medium or Low from the score's size and how far the factors agree | M |
| FR-SIG-04 | For BUY signals, give an entry price, an ATR-based stop-loss, a target and a share quantity sized to the risk per trade | M |
| FR-SIG-05 | Never size a position above the maximum share of the account set in config | M |
| FR-SIG-06 | Let the user override a stock's signal in config, with a note saying why | S |
| FR-SIG-07 | For every signal, give a plan of when to sell and when to buy again, as price levels and score conditions with typical holding time from the backtest; no date forecasts | S |

### 3.8 Backtesting and tracking (EVAL)

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-EVAL-01 | Backtest the short-term technical strategy on history, including commission and fees | M |
| FR-EVAL-02 | Report total return, CAGR, maximum drawdown, win rate and number of trades, next to buy-and-hold | M |
| FR-EVAL-03 | Append every signal issued to a log file (CSV or SQLite) | M |
| FR-EVAL-04 | After 5 and 20 trading days, record what each logged signal actually returned and report hit rate per horizon | M |
| FR-EVAL-05 | Run paper trades from the signals and track their value | C |

### 3.9 Reports and interface (UI)

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-UI-01 | Offer command-line commands: analyze, backtest, evaluate, demo | M |
| FR-UI-02 | Print a summary table in the terminal | M |
| FR-UI-03 | Write a dated HTML and Markdown report with signals, reasons, headlines and risk levels | M |
| FR-UI-04 | Show a reminder in every report that the signals are not financial advice | M |
| FR-UI-05 | Send the daily summary by email or Telegram | C |
| FR-UI-06 | Offer a web dashboard with charts | C |
| FR-UI-07 | In the web app, let the user search any PSX stock, run the analysis on demand and edit the watchlist; local use only, no login | S |

## 4. Non-functional requirements

| ID | Area | Requirement |
| --- | --- | --- |
| NFR-01 | Performance | A full daily run for 20 stocks finishes in under 5 minutes on a normal laptop, model retraining excluded |
| NFR-02 | Reliability | If one stock's data fails, that stock is skipped, the run carries on, and the failure is shown in the report |
| NFR-03 | Reliability | If a data source changes format, the bot stops with a clear error. It never produces signals from bad data without saying so. |
| NFR-04 | Accuracy honesty | Every accuracy figure is measured on data the model was not trained on (out-of-sample) and shown next to a baseline |
| NFR-05 | No look-ahead | Features for a given day use only data available at that day's close. A unit test checks this. |
| NFR-06 | Security | API keys come from environment variables or a .env file that is never committed to git. No broker passwords are stored. |
| NFR-07 | Security | Downloaded text (headlines, pages) is treated as data. It is never run as code or followed as instructions. |
| NFR-08 | Maintainability | Code is split into modules with one job each, has type hints, and has tests for indicators, scoring and position sizing |
| NFR-09 | Configurability | Watchlist, weights, thresholds, risk limits and costs can all be changed in config.yaml without touching code |
| NFR-10 | Reproducibility | Each report records the config, data dates and model version used, so any signal can be traced back |
| NFR-11 | Cost | Runs on free data sources. LLM news scoring is optional, and its use is limited by settings in config. |
| NFR-12 | Compliance | For personal use only. PSX data is not redistributed, and every report says the signals are not financial advice. |

## 5. External interfaces and data sources

Every input comes from a free source or from the user's config file. Paid vendors are the upgrade path if free data proves unreliable.

| Interface | Source | Data | Access | Risk |
| --- | --- | --- | --- | --- |
| PSX prices | [psxdata](https://psxdata.readthedocs.io/) library (PSX data portal) | Daily OHLCV, screener snapshot, index constituents | Free, no key | Unofficial; can break when PSX changes its site |
| Global markets | yfinance (Yahoo Finance) | Brent, USD/PKR, S&P 500, gold, US Dollar Index | Free, no key | Rate limits; occasional gaps |
| News | RSS feeds (Business Recorder, Dawn, Express Tribune) and Google News RSS | Headlines, links, dates | Free | Feed addresses change; headlines only, not full articles |
| LLM scoring | Anthropic API (Claude) | Sentiment score, impact and horizon per headline | Paid per use; API key | Cost; must be optional |
| Local economic inputs | config.yaml, updated by the user | SBP rate, rate trend, CPI, IMF status | Manual | Goes stale if not updated |
| Licensed data (later) | PSX-authorised vendors such as Capital Stake | Real-time quotes, financial statements | Paid licence | Cost |
| Output | Local reports/ and logs/ folders | HTML and Markdown reports, signal log | File system | None |

**Command-line interface:**

```
python main.py analyze [--symbols ENGRO LUCK] [--no-news] [--no-macro]
python main.py backtest ENGRO
python main.py evaluate        # score past signals against what happened
python main.py demo            # full run on synthetic data, offline
```

## 6. Acceptance criteria

Version 1.0 is accepted when it passes all the technical checks below and then completes a 3-month paper-tracking period. Real money comes only after that.

| # | Criterion | Checks requirements |
| --- | --- | --- |
| AC-1 | `python main.py demo` runs from start to finish offline and writes a report | FR-DATA-05, FR-UI-01 to 03 |
| AC-2 | `python main.py analyze` produces signals for all 8 default stocks from live PSX data, with reasons | FR-DATA-01, FR-TECH, FR-SIG |
| AC-3 | All unit tests pass, including the no-look-ahead test | NFR-05, NFR-08 |
| AC-4 | The ML accuracy shown in the report is out-of-sample and sits next to its baseline. The model switches off when it has no edge. | FR-ML-03, FR-ML-04, NFR-04 |
| AC-5 | With news or global data switched off or unavailable, the run still finishes and shows the gap | FR-MACRO-04, NFR-02 |
| AC-6 | No BUY signal sizes a position that risks more than the configured % of the account | FR-SIG-04, FR-SIG-05 |
| AC-7 | Backtest results include costs and are shown next to buy-and-hold | FR-EVAL-01, FR-EVAL-02 |
| AC-8 | After 60 trading days of logged signals, the evaluate command reports hit rate and average return per horizon | FR-EVAL-03, FR-EVAL-04 |
| AC-9 | Go-live decision: over 3 months of tracking, the short-term BUY signals beat the KSE-100 after costs. The user makes this call. | Business goal |

Open questions:

- [ ] Which broker will the user trade through, and what are its exact commission and fees?
- [ ] Should the default watchlist be widened to the full KSE-30?
- [ ] Is a monthly budget for Claude news scoring acceptable, and how much?
