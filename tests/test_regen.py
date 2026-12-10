"""The committed follow-up result files are what their analyses give on the committed calls (no model call)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/verification"))

import regen  # noqa: E402


def test_follow_up_results_equal_their_recomputation(capsys, monkeypatch):
    monkeypatch.chdir(ROOT)
    assert regen.main(["arms.json", "optattack.json", "variance.json", "domains.json"]) == 0, capsys.readouterr().out


def test_differences_names_each_changed_field():
    assert regen.differences({"a": {"b": 1, "c": [1, 2]}}, {"a": {"b": 2, "c": [1, 3]}}) == [".a.b", ".a.c[1]"]
    assert regen.differences({"a": 1}, {"a": 1}) == []
    assert regen.differences({"a": 1}, {}) == [".a"]
