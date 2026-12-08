# One entry point for every command. `make` alone lists them.
# Extra flags: make analyze ARGS="--no-news"   Symbol/table: make backtest SYMBOL=LUCK
RUN := uv run python main.py
WEB := uv run uvicorn api:app --host 127.0.0.1 --port 8000
SYMBOL ?= LUCK
TABLE ?= signals
ARGS ?=

.PHONY: help setup web web-dev start schedule dashboard daily analyze demo backtest train evaluate export test lint check

help:  ## list commands
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | sed -E 's/:.*## /\t/' | expand -t 12

setup: web  ## install dependencies (Python 3.11 via uv, Node 22 for the web app)
	uv sync

web:  ## build the web app into web/dist
	cd web && npm ci && npm run build

web-dev:  ## web app with live reload on http://127.0.0.1:5173 (needs `make dashboard` too)
	cd web && npm run dev

start:  ## scheduler + web app together; Ctrl+C stops both
	@$(RUN) schedule $(ARGS) & S=$$!; trap 'kill $$S 2>/dev/null' EXIT INT TERM; \
	$(WEB)

schedule:  ## keep running: daily run Mon-Fri 17:30 Pakistan time
	$(RUN) schedule $(ARGS)

dashboard:  ## web app on http://127.0.0.1:8000 (local only: never change --host)
	$(WEB)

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
