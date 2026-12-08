# One entry point for every command. `make` alone lists them.
# Extra flags: make analyze ARGS="--no-news"   Symbol/table: make backtest SYMBOL=LUCK
RUN := uv run python main.py
SYMBOL ?= LUCK
TABLE ?= signals
ARGS ?=

.PHONY: help setup start schedule dashboard daily analyze demo backtest train evaluate export test lint check

help:  ## list commands
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | sed -E 's/:.*## /\t/' | expand -t 12

setup:  ## install dependencies (Python 3.11)
	uv sync

start:  ## scheduler + dashboard together; Ctrl+C stops both
	@$(RUN) schedule $(ARGS) & S=$$!; trap 'kill $$S 2>/dev/null' EXIT INT TERM; \
	uv run streamlit run dashboard.py

schedule:  ## keep running: daily run Mon-Fri 17:30 Pakistan time
	$(RUN) schedule $(ARGS)

dashboard:  ## web UI on http://127.0.0.1:8501
	uv run streamlit run dashboard.py

daily:  ## one scheduled-style run now (skips if no new price bar)
	$(RUN) daily

analyze:  ## signals + report now
	$(RUN) analyze $(ARGS)

demo:  ## offline run on synthetic prices
	$(RUN) demo

backtest:  ## backtest one symbol: make backtest SYMBOL=LUCK
	$(RUN) backtest $(SYMBOL)

train:  ## ML walk-forward + edge gate
	$(RUN) train $(ARGS)

evaluate:  ## hit rate + return after costs vs KSE-100
	$(RUN) evaluate

export:  ## table to CSV: make export TABLE=signals
	$(RUN) export $(TABLE)

test:  ## run tests
	uv run pytest -q

lint:  ## ruff
	uv run ruff check .

check: lint test  ## lint + tests
