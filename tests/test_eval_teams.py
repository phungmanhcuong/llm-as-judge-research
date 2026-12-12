"""Eval-target judge teams, runner and scorer with fake models: no network, no model call.

Pinned: each team's aggregation rule (rubric: any FAIL = faulty; panel: majority, one missing vote tolerated; debate
and lead: the final call decides); the judge never sees label or evidence; fake judges give the expected scores
(right 100%, wrong 0%, faulty-always 50% balanced, silent = all no verdict)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "eval_targets"))
import et_common as common  # noqa: E402
import et_run as runner  # noqa: E402
import et_score as score  # noqa: E402
import teams  # noqa: E402


def item(i, label, target="research"):
    content = {"research": dict(title=f"t{i}", text="[s1] A. [s2] B.", data={"x": 1}),
               "pr": dict(title=f"t{i}", description="d", diff="+a", repo="r"),
               "workflow": dict(task="t", steps=[dict(i=1, action="a", tool="x", input={}, output=1)], final="1")}[target]
    return dict(id=f"{target}-{i:03d}", target=target, source="simulated", label=label,
                fault_type=common.FAULT_TYPES[target][0] if label == "faulty" else None,
                fault_location="s2" if label == "faulty" else None, content=content,
                evidence={"secret": "GOLD-EVIDENCE"}, pair_id=None)


@pytest.fixture
def fake_model(monkeypatch):
    """judge.call answers from a script: a function of (model, system, user) -> text."""
    seen = []

    def install(fn):
        def call(model, system, user, sample=0, timeout=600):
            seen.append((model, system, user))
            text = fn(model, system, user)
            return dict(text=text, ok=text is not None, model_used=[model], error=None if text else "empty")
        monkeypatch.setattr(teams.judge, "call", call)
        return seen
    return install


def test_render_never_shows_label_or_evidence():
    for t in common.TARGETS:
        s = teams.render(item(1, "faulty", t))
        assert "GOLD-EVIDENCE" not in s and "faulty" not in s.lower() and common.FAULT_TYPES[t][0] not in s


def test_solo_parses_verdict_and_location(fake_model):
    fake_model(lambda m, s, u: "reasoning\nVERDICT: **FAULTY**\nLOCATION: s2")
    r = teams.t1_solo(item(1, "faulty"))
    assert r["verdict"] == "faulty" and r["location"] == "s2" and r["calls"] == 1 and r["ok"]


def test_rubric_any_fail_is_faulty_and_all_pass_is_clean(fake_model):
    fake_model(lambda m, s, u: "CHECK: FAIL\nLOCATION: s2" if "multiple comparisons" in s else "CHECK: PASS\nLOCATION: none")
    r = teams.t2_rubric(item(1, "faulty"))
    assert r["verdict"] == "faulty" and r["failed"] == [4] and r["calls"] == 6
    fake_model(lambda m, s, u: "CHECK: PASS\nLOCATION: none")
    assert teams.t2_rubric(item(2, "clean"))["verdict"] == "clean"
    fake_model(lambda m, s, u: "no format")
    assert teams.t2_rubric(item(3, "clean"))["verdict"] is None


def test_panel_majority_tolerates_one_missing_vote(fake_model):
    answers = {teams.PANEL[0]: "VERDICT: FAULTY\nLOCATION: s2", teams.PANEL[1]: None, teams.PANEL[2]: "VERDICT: FAULTY\nLOCATION: s2"}
    fake_model(lambda m, s, u: answers[m])
    r = teams.t3_panel(item(1, "faulty"))
    assert r["verdict"] == "faulty" and r["location"] == "s2" and r["ok"] and r["calls"] == 3
    answers[teams.PANEL[2]] = "VERDICT: CLEAN\nLOCATION: none"
    assert teams.t3_panel(item(2, "faulty"))["verdict"] is None  # 1-1 with one missing: no majority


def test_debate_runs_two_rounds_and_the_adjudicator_decides(fake_model):
    seen = fake_model(lambda m, s, u: "VERDICT: CLEAN\nLOCATION: none" if "adjudicator" in s else "argument")
    r = teams.t4_debate(item(1, "clean"))
    assert r["verdict"] == "clean" and r["calls"] == 5
    assert "Critic, turn 2" in seen[-1][2] and "Defender, turn 2" in seen[-1][2]


def test_lead_plans_checks_runs_workers_and_decides(fake_model):
    def ans(m, s, u):
        if "Write 3 to 5" in s:
            return 'Checks: ["check the number in s2", "check the citation"]'
        if "specialist reviewer" in s:
            return "CHECK: FAIL\nLOCATION: s2"
        return "VERDICT: FAULTY\nLOCATION: s2"
    fake_model(ans)
    r = teams.t5_lead(item(1, "faulty"))
    assert r["verdict"] == "faulty" and r["calls"] == 4 and r["checks"] == ["check the number in s2", "check the citation"]
    fake_model(lambda m, s, u: "no list")
    assert teams.t5_lead(item(2, "faulty"))["verdict"] is None


@pytest.mark.parametrize("rule,bal,nv", [("right", 1.0, 0.0), ("wrong", 0.0, 0.0), ("faulty", 0.5, 0.0), ("silent", 0.0, 1.0)])
def test_runner_and_scorer_with_fake_judges(tmp_path, rule, bal, nv):
    items = [item(i, "faulty" if i % 2 else "clean") for i in range(40)]
    path = common.save("research", items, tmp_path / "items.jsonl")
    out = tmp_path / f"run-{rule}"
    assert runner.main(["--team", "T1", "--target", "research", "--out", str(out), "--items", str(path),
                        "--fake", rule, "--workers", "2"]) == 0
    rows = [json.loads(l) for l in open(out / "results.jsonl")]
    s = score.score_rows(rows)
    assert s["balanced_accuracy"]["value"] == bal and s["no_verdict"]["rate"] == nv
    if rule == "right":
        assert s["location_hit"]["rate"] == 1.0


def test_location_matching():
    assert score.located("s3", "s3") and not score.located("s3", "s13")
    assert score.located("step 4", "Step 4: the join") and not score.located("step 4", "step 14")
    assert score.located("lib/stats.py:42", "stats.py:44") and not score.located("lib/stats.py:42", "stats.py:50")
    assert not score.located("lib/stats.py:42", "other.py:42") and not score.located("s3", None)


def test_only_the_first_named_location_counts():
    assert score.located("s3", "s3, s5") and not score.located("s3", "s2, s3, s5")
    assert not score.located("step 4", "step 2 or step 4") and score.located("a/b.py:10", "b.py:11 and c.py:3")
    assert not score.located("a/b.py:10", "c.py:3 and b.py:10")
