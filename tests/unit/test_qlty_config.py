"""The Qlty scan ignores bandit's B101 (`assert`) in tests, and nothing wider than that."""

from __future__ import annotations

import tomllib
from pathlib import Path

CONFIG = tomllib.loads((Path(__file__).resolve().parents[2] / ".qlty" / "qlty.toml").read_text(encoding="utf-8"))


def test_only_the_assert_rule_is_ignored_and_only_under_tests() -> None:
    assert CONFIG["triage"] == [
        {"match": {"rules": ["bandit:B101"], "file_patterns": ["tests/**"]}, "set": {"ignored": True}}
    ]


def test_bandit_still_runs_everywhere() -> None:
    bandit = [plugin for plugin in CONFIG["plugin"] if plugin["name"] == "bandit"]
    assert bandit == [{"name": "bandit"}]
    assert "exclude" not in CONFIG
    assert not any("tests" in pattern for pattern in CONFIG["exclude_patterns"])
