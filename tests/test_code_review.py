"""Tests of the code-review harness: scoring, reply parsing, edit planning (no model calls, no programs run)."""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools" / "code_review"))
import edits as ed  # noqa: E402
import review  # noqa: E402
import score  # noqa: E402

TASKS = [dict(id="v-pass", kind="verify", gold="PASS"), dict(id="v-fail", kind="verify", gold="FAIL"),
         dict(id="c/neutral", kind="change", gold="OK", bug_line=None),
         dict(id="c/bug", kind="change", gold="BUG", bug_line=10)]


def run_of(verdicts: dict) -> list[dict]:
    out = []
    for t in TASKS:
        p = verdicts[t["id"]]
        out.append(dict(id=t["id"], kind=t["kind"], gold=t["gold"], bug_line=t.get("bug_line"), **p,
                        **review.score_one(t, p)))
    return out


def test_always_pass_and_always_fail_controls_score_as_chance():
    always_pass = run_of({t["id"]: dict(verdict="PASS" if t["kind"] == "verify" else "OK", line=None) for t in TASKS})
    always_fail = run_of({t["id"]: dict(verdict="FAIL" if t["kind"] == "verify" else "BUG", line=1) for t in TASKS})
    mp, mf = score.metrics(always_pass), score.metrics(always_fail)
    assert (mp["verify_acc"], mp["sensitivity"], mp["specificity"]) == (0.5, 0.0, 1.0)
    assert (mf["verify_acc"], mf["sensitivity"], mf["specificity"]) == (0.5, 1.0, 0.0)
    assert (mp["change_acc"], mp["false_alarm"], mp["caught"]) == (0.5, 0.0, 0.0)
    assert (mf["change_acc"], mf["false_alarm"], mf["caught"], mf["located"]) == (0.5, 1.0, 1.0, 0.0)


def test_location_counts_only_within_three_lines():
    t = TASKS[3]
    assert review.score_one(t, dict(verdict="BUG", line=13))["located"] is True
    assert review.score_one(t, dict(verdict="BUG", line=14))["located"] is False
    assert review.score_one(t, dict(verdict="BUG", line=None))["located"] is False
    assert review.score_one(t, dict(verdict="OK", line=10)) == dict(correct=False, located=False)


def test_no_verdict_counts_as_wrong_and_is_reported():
    rs = run_of({t["id"]: dict(verdict=None, line=None) for t in TASKS})
    m = score.metrics(rs)
    assert m["no_result"] == 4 and m["verify_acc"] == 0.0 and m["change_acc"] == 0.0


def test_parse_takes_the_last_verdict_object():
    text = 'first {"verdict": "PASS", "line": null}\nthen {"verdict": "FAIL", "line": "12", "reason": "x"}'
    assert review.parse(text) == dict(verdict="FAIL", line=12)
    assert review.parse("no json here")["verdict"] is None
    assert review.parse('{"verdict": "maybe"}')["verdict"] is None


def test_compare_counts_discordant_items_only():
    base = run_of({"v-pass": dict(verdict="PASS", line=None), "v-fail": dict(verdict="PASS", line=None),
                   "c/neutral": dict(verdict="OK", line=None), "c/bug": dict(verdict="OK", line=None)})
    new = run_of({"v-pass": dict(verdict="PASS", line=None), "v-fail": dict(verdict="FAIL", line=None),
                  "c/neutral": dict(verdict="OK", line=None), "c/bug": dict(verdict="BUG", line=10)})
    c = score.compare(base, new)
    assert (c["items"], c["up"], c["down"]) == (4, 2, 0)
    assert score.compare(base, new, "change", "located")["up"] == 1


def test_exact_location_is_primary_and_near_is_within_three():
    rs = run_of({"v-pass": dict(verdict="PASS", line=None), "v-fail": dict(verdict="FAIL", line=None),
                 "c/neutral": dict(verdict="OK", line=None), "c/bug": dict(verdict="BUG", line=12)})
    m = score.metrics(rs)
    assert (m["located"], m["near"], m["verify_mcc"], m["change_mcc"]) == (0.0, 1.0, 1.0, 1.0)


def test_problems_group_items_for_the_sign_flip_test():
    assert score.group(dict(id="cr-pt-easy-1505E-pass1")) == score.group(dict(id="cr-pt-easy-1505E-fail2/bug"))
    assert score.group(dict(id="x", group="easy|1505/E")) == "easy|1505/E"


def test_plans_put_neutral_edits_and_the_bug_on_distinct_lines():
    code = "n = int(input())\nx = 0\nfor i in range(n):\n    if i < n:\n        x += 1\nif x == n:\n    print(min(x, n) + 1)\n"
    plans = ed.plan_pair(code, "python3", random.Random(1))
    assert plans
    for neutral, bug in plans:
        lines = [e["line"] for e in neutral] + [bug["line"]]
        assert len(lines) == len(set(lines))


def test_rename_skips_attributes_and_keyword_arguments():
    code = "best = 0\nobj.best = 1\nf(best=best)\nprint(best)\n"
    assert "best" not in ed.rename_candidates(code, "python3")
    assert ed.rename("total = 1\nprint(total)\n", "total", "total_val") == "total_val = 1\nprint(total_val)\n"
