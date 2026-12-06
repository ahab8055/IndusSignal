"""Streamlit dashboard, local only (127.0.0.1 via .streamlit/config.toml). FR-UI-06.

Phase 4: Settings page. Run: uv run streamlit run dashboard.py
Read-only over pipeline output; only writes user_settings.yaml. Never shows API keys.
"""

import datetime as dt

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from psxbot import db, llm
from psxbot.config import load_config

load_dotenv()
cfg = load_config()

st.title("Settings")

st.subheader("News scoring model")
options = llm.choices(cfg)
if cfg.news_llm not in options:  # e.g. an Ollama model not pulled yet
    options.insert(0, cfg.news_llm)
pick = st.selectbox("Provider / model", options, index=options.index(cfg.news_llm))
if st.button("Save"):
    llm.save_choice(pick)
    st.success(f"Saved {pick} to user_settings.yaml. `--llm` on the CLI still overrides it.")

st.subheader("API keys (.env)")
st.table(pd.DataFrame([{"provider": p, "key": "set" if ok else "not set"}
                       for p, ok in llm.key_status().items()]))
st.caption("Keys are read from .env only; this page never shows or accepts them.")

st.subheader("LLM spend this month")
con = db.connect()
spent, cap = llm.month_spend(con, dt.date.today()), cfg.llm_monthly_cap_usd
st.metric("Paid providers", f"${spent:.2f} of ${cap:.2f}")
st.progress(min(spent / cap, 1.0) if cap else 1.0)
st.caption("Ollama is free and counts $0. At the cap, news falls back to keywords.")
