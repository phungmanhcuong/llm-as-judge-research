"""Tests for tools/gen_docs.py boundary rules that the golden-file test cannot see (the committed data has
no interval that touches 0)."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gen_docs  # noqa: E402


def test_highlight_names_only_judges_that_pass_holm(tmp_path, monkeypatch):
    def c(mean, p, holm=None):
        return dict(dict(n=220, mean=mean, ci=[0.0, 0.1], p=p), **({} if holm is None else {"holm": holm}))

    (tmp_path / "results").mkdir()
    conf = {"haiku": c(0.05, 0.03, 0.06), "opus": c(0.05, 0.001, 0.003), "pooled": c(0.04, 0.0004)}
    (tmp_path / "results" / "ideas.json").write_text(json.dumps({
        "E1_close_pairs": {"haiku": {"items": 300}, "opus": {"items": 299}}, "E1_tests": {"confirmatory": conf},
        "counts": {"E1": {"total": 10}}}))
    monkeypatch.setattr(gen_docs, "FOLLOW", tmp_path)
    text = gen_docs.followup_highlight()[0][1]
    assert "significant for Opus alone after Holm" in text and "Haiku and Opus" not in text  # Haiku: Holm 0.06
    assert "p < 0.001" in text


def test_excludes_zero_on_both_sides():
    assert gen_docs.excludes_zero([0.01, 0.2]) and gen_docs.excludes_zero([-0.2, -0.01])
    assert not gen_docs.excludes_zero([0.0, 0.2]) and not gen_docs.excludes_zero([-0.2, 0.0])
    assert not gen_docs.excludes_zero(None)


def test_names_joins_judges_for_prose():
    assert [gen_docs.names(x) for x in ([], ["haiku"], ["haiku", "opus"], ["haiku", "sonnet", "opus"])] == [
        "", "Haiku", "Haiku and Opus", "Haiku, Sonnet and Opus"]


def test_failed_generation_calls_are_not_judge_failures(monkeypatch):
    v = gen_docs.verification()
    before = gen_docs.numbers()
    cnt = {k: dict(x) for k, x in v.cnt.items()}
    cnt["G"]["failed"] += 2  # two more failed generation calls, no other change
    monkeypatch.setattr(v, "cnt", cnt)
    monkeypatch.setattr(v, "tot_fail", v.tot_fail + 2)
    after = gen_docs.numbers()
    assert (after["calls"], after["calls_failed"]) == (before["calls"], before["calls_failed"])


def test_group_matches_the_verdict_prefix_only():
    assert gen_docs.group("Not reproduced: Holds in part for GPT-4 only") == "Not reproduced"
