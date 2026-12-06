"""Smoke test for the Settings page. FR-UI-06 (part), NFR-11."""

import shutil
from pathlib import Path

import yaml
from streamlit.testing.v1 import AppTest

from psxbot import llm

ROOT = Path(__file__).resolve().parent.parent


def test_fr_ui_06_settings_page_saves_choice_and_hides_keys(tmp_path, monkeypatch):
    shutil.copy(ROOT / "config.yaml", tmp_path / "config.yaml")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-very-secret")
    monkeypatch.setattr(llm, "ollama_models", lambda: ["ollama/qwen3:8b"])
    at = AppTest.from_file(str(ROOT / "dashboard.py")).run()
    assert not at.exception
    page = repr([e.value for e in at.main if hasattr(e, "value")]) + repr(at.table)
    assert "sk-very-secret" not in page
    at.selectbox[0].select("keywords").run()
    at.button[0].click().run()
    assert yaml.safe_load((tmp_path / "user_settings.yaml").read_text()) == {
        "news_llm": "keywords"}
