---
title: CLI
tags: [architecture, interface]
source: SRS §5
---

# Command-line Interface

```
python main.py analyze [--symbols ENGRO LUCK] [--no-news] [--no-macro]
python main.py backtest ENGRO
python main.py evaluate        # score past signals against what happened
python main.py daily           # scheduled run (started by `schedule`): skip w/o new bar, backup, Telegram
python main.py demo            # full run on synthetic data, offline
python main.py export signals   # any DB table → CSV
python main.py analyze --llm ollama/qwen3:8b   # override news model
make dashboard                  # web app on 127.0.0.1:8000 (api.py + web/)
```

Implemented in [[main.py]] (FR-UI-01). `demo` = AC-1, `analyze` = AC-2, `evaluate` = AC-8 → [[Acceptance Criteria]].
