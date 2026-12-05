# PSX Analysis Bot — Preliminary Design Review

Dec 4, 2026 · @Ahab

## 1. Design summary

The bot is a modular Python pipeline that runs once a day after the PSX close. It turns five factor scores into BUY, HOLD or SELL signals for two horizons: technical, ML, news, economic and fundamental. This review checks that design against the SRS before most of the code is written.

**Design goals, in priority order:**

1. **Honest output.** Never show accuracy the model has not earned. Switch off any factor that adds no value.
2. **Explainable signals.** Every score comes with plain-language reasons the trader can check.
3. **Hard to break.** If one source fails, the run still finishes, with the gap marked.
4. **Tunable without code.** All weights, thresholds and risk limits live in config.yaml.
5. **Cheap to run.** Free data sources by default; Claude is used only where it adds clear value (news scoring).

**Current status:** config.yaml, the config loader and the price-data module are written. Everything else is designed here and not yet built.

## 2. Architecture

&#91;embedded content: daily pipeline · 4 sources, 5 factors, 1 engine\]

Data flows top to bottom once a day. Each analysis box turns its source into a score from -1 to +1, and the engine combines those scores. The dashed box is the only step that touches money, and it stays with you.

## 3. Module design

Each module has one job and talks to the others only through pandas DataFrames or small dataclasses. That means any module can be tested or swapped on its own.

| Module | Job | Inputs | Outputs | SRS |
| --- | --- | --- | --- | --- |
| config.py | Load and validate settings; normalise weights so they add up to 1 | config.yaml | Settings dict | NFR-09 |
| prices.py | Get OHLCV from CSV, psxdata or synthetic data; clean it | Symbol, days | Date-indexed DataFrame | FR-DATA-01 to 05 |
| technical.py | Calculate indicators; produce short-term and long-term scores with reasons | Prices | Indicator frame, score, reasons | FR-TECH |
| ml\_model.py | Build features and labels; walk-forward training; predict | Indicator frames, all stocks | Probability, accuracy, baseline, edge flag | FR-ML |
| news.py | Fetch RSS and Google News; filter by keywords and date | Watchlist keywords | Headlines with date, source, link | FR-NEWS-01, 02 |
| sentiment.py | Score headlines with the keyword list or Claude; apply recency decay | Headlines | Score per stock and for the market; top 3 headlines | FR-NEWS-03 to 06 |
| macro.py | Get global factor changes; apply local inputs and sector sensitivity | config, yfinance | Market score, score per sector | FR-MACRO |
| fundamentals.py | Read screener values or overrides; score valuation | Symbol, config | Score or None | FR-FUND |
| signals.py | Weighted combination, action, confidence, stop, target, size | All factor scores | Signal object per stock and horizon | FR-SIG |
| backtest.py | Simulate the technical strategy with costs | Prices, config | Performance stats | FR-EVAL-01, 02 |
| tracker.py | Log signals; record what they returned after 5 and 20 days | Signals, later prices | signals.csv, hit-rate stats | FR-EVAL-03, 04 |
| report.py | Terminal table, HTML and Markdown reports | Signals, stats | Files in reports/ | FR-UI-02 to 04 |
| main.py | Command-line entry point; runs the pipeline | CLI arguments | Exit code, reports | FR-UI-01 |

## 4. Scoring and signal logic

Each factor gives a score s from -1 (bearish) to +1 (bullish). For each horizon, the combined score is a weighted average over only the factors that are available, so a missing factor never pulls the score toward zero.

```latex
S = \frac{\sum_{i \in A} w_i s_i}{\sum_{i \in A} w_i}
```

A is the set of factors available for that stock today. An ML model with no edge counts as unavailable.

**Default weights**

| Horizon | Technical / trend | ML model | News | Economic | Fundamentals |
| --- | --- | --- | --- | --- | --- |
| Short term | 0.40 | 0.25 | 0.25 | 0.10 | — |
| Long term | 0.30 | — | 0.15 | 0.20 | 0.35 |

**Action:** BUY if S > 0.25; SELL if S < -0.25; otherwise HOLD.

**Confidence:** agreement = the share of available factors whose sign matches S. Then c = |S| × agreement. High if c ≥ 0.35, Medium if c ≥ 0.15, Low below that.

**ML score:** s = 2 × (p - 0.5), where p is the model's probability that the 5-day return beats costs. It is used only when walk-forward accuracy beats the majority-class baseline by at least 2 percentage points.

**News score:** a weighted average of headline scores, where each headline's weight halves every 3 days (weight = 0.5 ^ (age in days / 3)). Company headlines count fully, sector headlines half, market headlines a quarter.

**Economic score:** each global factor's 20-day % change is turned into tanh(change / 5%). The market part averages these, each multiplied by +1 or -1 for its effect. The sector part multiplies them by the sector sensitivity, and the SBP rate trend adds ±0.3.

**Risk and position size (BUY signals only)**

- Short-term stop = entry - 2 × ATR14. Long-term stop = entry - 4 × ATR14.
- Target = entry + 2 × (entry - stop).
- Shares = (account × risk %) ÷ (entry - stop), capped so the position is at most 20% of the account, and rounded down.

Worked example: a Rs 1,000,000 account risking 1% has Rs 10,000 at risk. With an entry at Rs 300 and ATR of 6, the stop is Rs 288, so the position is 10,000 ÷ 12 = 833 shares (Rs 249,900). That is above the 20% cap, so it is cut to 666 shares.

## 5. Data storage and file layout

Everything is stored as local files: no database server, nothing in the cloud. The signal log is the most important file, because it is the only record of how good the bot really is.

```
psx_bot/
├── CLAUDE.md              # project rules for Claude Code
├── config.yaml            # watchlist, weights, risk, manual economic inputs
├── .env                   # ANTHROPIC_API_KEY (never committed)
├── main.py                # command-line entry point
├── psxbot/                # one file per module (section 3)
├── tests/                 # pytest unit tests
├── data/
│   ├── csv/               # optional manual price files, SYMBOL.csv
│   └── cache/             # downloaded prices and headlines
├── models/                # trained model files, e.g. ml_2026-12-04.joblib
├── logs/
│   └── signals.csv        # every signal ever issued
└── reports/               # report_2026-12-04.html / .md
```

**signals.csv columns**

| Column | Type | Example |
| --- | --- | --- |
| date | date | 2026-12-04 |
| symbol | text | LUCK |
| horizon | short / long | short |
| action | BUY / HOLD / SELL | BUY |
| score | number, -1 to 1 | 0.41 |
| confidence | High / Medium / Low | Medium |
| price | PKR | 1,050.00 |
| stop, target | PKR | 1,010.00, 1,130.00 |
| factor\_scores | JSON | {"technical":0.6,"news":0.2,…} |
| model\_version | text | ml\_2026-11-30 |
| ret\_5d, ret\_20d | %, filled in later | 2.3 |
| user\_action | text, filled in by the user | bought 200 |

## 6. Technology choices

| Decision | Choice | Alternative considered | Why |
| --- | --- | --- | --- |
| Language | Python 3.11+ | Node.js | Best libraries for data and ML; psxdata needs 3.11 |
| PSX data | psxdata | pypsx, paid vendor API | Free, actively maintained, deals with PSX site changes; paid vendor kept as a fallback |
| Indicators | Hand-written in pandas | TA-Lib | No compiled dependency; each formula can be read and tested |
| ML model | scikit-learn HistGradientBoosting | LSTM / deep learning | Works on small tabular data, fast, less prone to overfitting; deep learning needs far more data than the PSX offers |
| News scoring | Keyword list + optional Claude (Haiku) | FinBERT | Keyword list is free and offline; Claude understands Pakistani context (circular debt, IMF tranche) with no training |
| Storage | CSV + joblib files | SQLite, PostgreSQL | Simplest for one user; move to SQLite when the log passes about 50,000 rows |
| Scheduling | cron / Windows Task Scheduler | Always-running service | Nothing to babysit; a daily run is enough |
| Reports | Static HTML + Markdown | Streamlit dashboard | No server; a dashboard is a v2 option |

## 7. Risks and mitigations

The biggest risk is not a bug. It is a backtest that looks good on paper but fails with real money. Most of the defences below exist to catch that.

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Overfitting: the model memorises the past instead of finding a real pattern | High | High | Walk-forward testing only; a baseline comparison; the model switches off when it has no edge; few features |
| Look-ahead bias: features accidentally use future data | Medium | High | Labels are shifted forward on purpose; a unit test checks that no feature changes when future rows are added |
| psxdata breaks after a PSX site change | Medium | High | CSV fallback; a clear error; a paid vendor as plan B |
| News feeds change address or go quiet | Medium | Medium | Several feeds; the news factor drops out with a warning instead of reading as 0 |
| Thin trading in small caps distorts signals | Medium | Medium | Watchlist limited to liquid KSE-100 names; minimum average volume filter |
| Daily price limits and trading halts make stops fail | Low | Medium | Report shows the gap risk; position size capped at 20% |
| Manual economic inputs go stale | High | Low | Report shows each manual value's last-updated date and warns after 45 days |
| LLM misreads a headline or costs too much | Low | Low | Optional; JSON output checked against a schema; daily headline cap; keyword list as fallback |
| User trusts the bot too much | Medium | High | Confidence labels, reasons, a disclaimer, and the 3-month paper-tracking gate before real money |

## 8. Build plan with Claude Code

Build in six phases, one Claude Code session per phase. Commit to git after each phase, and don't start the next one until the exit check passes. Claude Code writes and tests the code. You review the changes, run the bot on live data, and make the trading-rule decisions.

**Setup (once):** install with `curl -fsSL https://claude.ai/install.sh | bash` (macOS, Linux, WSL) or `irm https://claude.ai/install.ps1 | iex` (Windows PowerShell). Then `cd psx_bot`, `git init`, and run `claude`. Put this SRS and PDR in a docs/ folder. Write a CLAUDE.md that tells Claude Code to read them, use Python 3.11, write tests for every module, never place orders, and never commit .env. ([Claude Code docs](https://code.claude.com/docs/en/overview))

| Phase | What to ask Claude Code | Exit check (you verify) |
| --- | --- | --- |
| 1. Data | "Implement prices.py and a cache per PDR section 3; add tests; add a demo command using synthetic data" | `python main.py demo` runs; live prices for ENGRO match your broker's closing prices |
| 2. Technical + backtest | "Implement technical.py and backtest.py per FR-TECH and FR-EVAL-01/02, with indicator unit tests" | Spot-check RSI and SMA against TradingView or your broker's chart; backtest includes costs |
| 3. ML model | "Implement ml\_model.py with walk-forward testing, a baseline and the no-edge switch, plus a no-look-ahead test" | Report shows out-of-sample accuracy next to the baseline; the test fails if you deliberately leak future data |
| 4. News + macro | "Implement news.py, sentiment.py and macro.py; Claude scoring optional, behind ANTHROPIC\_API\_KEY" | Top headlines per stock make sense to you; the run still completes with --no-news |
| 5. Signals + reports | "Implement signals.py, tracker.py and report.py per PDR section 4; the worked example must be a test case" | You read a full report and every BUY has reasons, a stop and a size you agree with |
| 6. Schedule + track | "Add an evaluate command and a cron / Task Scheduler setup guide" | The bot runs daily on its own; after 60 trading days, evaluate reports the hit rate |

**Working habits that help:**

- Use plan mode for each phase first, so Claude Code proposes the change before writing it. Correct the plan, then let it build.
- Point to requirement IDs ("implement FR-ML-03") so the code traces back to the SRS.
- Ask Claude Code to run the tests itself and fix failures before handing back.
- Review each diff. Pay closest attention to anything touching labels, dates or position sizing, because that is where expensive bugs hide.
- Keep sessions to one phase. Start a fresh session for the next phase rather than one long conversation.

## 9. Review checklist and decisions needed

The design passes review once every item below is ticked. The first four need your decision before phase 5 starts.

- [ ] Broker chosen, and its real commission and fees entered in config.yaml
- [ ] Risk per trade (default 1%) and maximum position size (default 20%) confirmed
- [ ] Default factor weights accepted, or changed
- [ ] Monthly budget for Claude news scoring agreed, or the feature left off
- [ ] Sector sensitivity table checked against your own knowledge of the PSX
- [ ] Every SRS "must have" requirement mapped to a module in section 3
- [ ] No-look-ahead and walk-forward approach accepted as the accuracy standard
- [ ] 3-month paper-tracking gate before real money accepted
