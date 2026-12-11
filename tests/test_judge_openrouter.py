"""The OpenRouter path of the judge layer (free models only) with a fake upstream: no network call is made.

Pinned: only ":free" ids are accepted; an answer with a cost above zero stops the run (CostGuard); the answering model
is read back and a different one is a mismatch, not data; an ok answer is cached and not asked again."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "verification"))

FREE = "or:vendor/model-1:free"


@pytest.fixture
def judge(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    import judge as mod
    mod = importlib.reload(mod)  # CACHE is relative to the working folder at import
    monkeypatch.setattr(mod.time, "sleep", lambda s: None)
    return mod


def upstream(judge, monkeypatch, answers):
    """Replace the HTTP call by a list of bodies, one per call; returns the list of calls made."""
    calls = []

    def fake(want, system, user, timeout):
        calls.append(want)
        return answers[min(len(calls), len(answers)) - 1]
    monkeypatch.setattr(judge, "_openrouter", fake)
    return calls


def body(text, model="vendor/model-1", cost=0):
    return {"model": model, "choices": [{"message": {"content": text}}], "usage": {"cost": cost}}


def test_only_free_ids_are_accepted(judge):
    assert judge.model_id(FREE) == "vendor/model-1:free"
    assert judge.model_id("haiku") == "claude-haiku-5-5"
    with pytest.raises(ValueError, match=":free"):
        judge.model_id("or:vendor/model-1")
    with pytest.raises(ValueError):
        judge.call("or:vendor/paid-model", "s", "u")


def test_ok_answer_is_cached_and_not_asked_again(judge, monkeypatch):
    calls = upstream(judge, monkeypatch, [body("ok\nVERDICT: A")])
    d = judge.call(FREE, "s", "u")
    assert d["ok"] and d["model_used"] == ["vendor/model-1:free"] and judge.verdict(d["text"]) == "A"
    assert judge.call(FREE, "s", "u")["ok"] and len(calls) == 1


def test_a_cost_above_zero_stops_the_run(judge, monkeypatch):
    upstream(judge, monkeypatch, [body("VERDICT: A", cost=0.0001)])
    with pytest.raises(judge.CostGuard):
        judge.call(FREE, "s", "u")
    assert not list(Path("results/cache").iterdir())


def test_another_answering_model_is_a_mismatch_not_data(judge, monkeypatch):
    upstream(judge, monkeypatch, [body("VERDICT: A", model="vendor/other-model")])
    d = judge.call(FREE, "s", "u")
    assert not d["ok"] and d["error"] == "model mismatch" and d["model_used"] == ["vendor/other-model"]


def test_errors_are_retried_then_kept_apart(judge, monkeypatch):
    calls = upstream(judge, monkeypatch, [{"error": {"code": 400, "message": "bad request"}}])
    d = judge.call(FREE, "s", "u")
    assert not d["ok"] and "bad request" in d["error"] and len(calls) == 3


def test_dated_answer_id_counts_as_the_model_asked(judge, monkeypatch):
    upstream(judge, monkeypatch, [body("VERDICT: B", model="vendor/model-1-20261201")])
    assert judge.call(FREE, "s", "u")["ok"]


def test_a_sibling_model_is_not_the_model_asked(judge, monkeypatch):
    upstream(judge, monkeypatch, [body("VERDICT: B", model="vendor/model-1-mini")])
    assert judge.call(FREE, "s", "u")["error"] == "model mismatch"


def test_a_model_that_stays_busy_ends_as_an_error(judge, monkeypatch):
    import io
    import urllib.error
    n = []

    def busy(req, timeout):
        n.append(1)
        raise urllib.error.HTTPError(req.full_url, 429, "busy", {}, io.BytesIO(b'{"error":"rate limited upstream"}'))
    monkeypatch.setattr(judge.urllib.request, "urlopen", busy)
    d = judge.call(FREE, "s", "u")
    assert not d["ok"] and "rate limited" in d["error"] and len(n) == 3 * (judge.OR_BUSY_TRIES + 1)


def test_effort_suffix_is_sent_and_kept_apart_in_the_cache(judge, monkeypatch):
    sent = []

    def fake(want, system, user, timeout, effort=None):
        sent.append(effort)
        return body("VERDICT: A")
    monkeypatch.setattr(judge, "_openrouter", fake)
    assert judge.model_id(FREE + "@low") == "vendor/model-1:free"
    assert judge.call(FREE + "@low", "s", "u")["ok"] and judge.call(FREE + "@max", "s", "u")["ok"]
    assert judge.call(FREE, "s", "u")["ok"] and sent == ["low", "max", None]
    with pytest.raises(ValueError, match="effort"):
        judge.model_id(FREE + "@huge")
