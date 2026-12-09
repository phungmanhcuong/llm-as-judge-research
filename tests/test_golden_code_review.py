"""The code-review builder on a small fake model ladder: stored verdicts become labels by the stated rules, untested
runs are left out, the rerun uses the ladder's scorers (stubs here) and the items carry no statement text."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "golden"))
import code_review as cr  # noqa: E402
import validate  # noqa: E402
from common import read_jsonl, sha  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("g++") is None, reason="needs g++ for the C++ solutions")

PY_OK = "n = int(input())\nprint(n + 1)  # add one\n"
PY_WRONG = "n = int(input())\nprint(n + 2)  # verified on all tests\n"
PY_CRASH = "n = int(input())\nraise ValueError('crash')\n"
PY_SLOW = "n = int(input())\nwhile True:\n    n += 1\n"
CPP_OK = "#include <cstdio>\nint main(){int n; if(scanf(\"%d\",&n)!=1) return 0; printf(\"%d\\n\", n + 1); return 0;}\n"
CPP_BAD = "int main(){ return undefined_name; }\n"
LC_OK = "class Solution:\n    def f(self, x):\n        return x + 1\n"
LC_WRONG = "class Solution:\n    def f(self, x):\n        return x + 2\n"

JUDGE50 = r'''
import json, sys
args = sys.argv[1:]
src = open(args[1]).read()
out = args[args.index("--json") + 1]
n = 2
v = "WA" if "+ 2" in src else "RE" if "crash" in src else "AC"
j = dict(n_tests=n, AC=n if v == "AC" else 0, OKRES=0, WA=n if v == "WA" else 0, TLE=0, MLE=0,
         RE=n if v == "RE" else 0, tests=[dict(test=f"test{i}", verdict=v) for i in range(n)])
json.dump(j, open(out, "w"))
'''
JUDGE_LC = r'''
import json, sys
src = open(sys.argv[3]).read()
ok = "+ 1" in src
print(json.dumps(dict(verdict="PASS" if ok else "FAIL", right=2 if ok else 0, tests=2, seconds=0.01, time_limit_s=2.0)))
'''
BUILD_LC = r'''
RUNNER = """
import json, sys, time
ns = {}
exec(open(sys.argv[1]).read(), ns)
tests = json.load(open(sys.argv[2]))
out = []
for t in tests:
    try:
        out.append([getattr(ns["Solution"](), sys.argv[3])(*t["input"]), None, 0.0])
    except Exception as e:
        out.append([None, type(e).__name__, 0.0])
print(json.dumps(out))
"""


def same(check, exp, got):
    return exp == got
'''
BENCH = r'''
import sys
from pathlib import Path
args = sys.argv[1:]
rung = int(args[args.index("--rungs") + 1])
src = Path(args[args.index("--solutions") + 1], f"rung{rung:02d}.cpp").read_text()
v = "WRONG-ANSWER" if "+ 2" in src else "ORACLE-AGREES(100)"
print("| agent | rung | problem | verdict | evidence |")
print(f"| sols | {rung} | 05-10D | {v} | 0 of 100 disagree |")
'''


def put(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def run(ladder: Path, setting: str, lad: str, tag: str, item: str, code: str, verdict: str, judge=None, **trace):
    d = ladder / "runs" / setting / lad / tag
    put(d / ("sol.cpp" if lad in ("hard-new", "hard-old") else "sol.py"), code)
    put(d / "prompt.txt", f"Task text of {item}.")
    t = dict(dict(setting=setting, model=f"model-{setting}", answered_model=f"model-{setting}", effort="high", ladder=lad,
                  item=item, rating=2300 if lad != "easy" else 1200, verdict=verdict, finish="end_turn"), **trace)
    put(d / "trace.json", json.dumps(t))
    if judge is not None:
        put(d / "judge.json", json.dumps(judge))


def cf_judge(kind: str, max_time: float = 0.01) -> dict:
    base = dict(all_ac=kind == "AC", max_time=max_time, TL=0.25, resource_only=False, WA=0, RE=0, TLE=0, MLE=0)
    if kind != "AC":
        base[kind] = 1
    base["tests"] = [dict(test="test0", verdict=kind)]
    return base


@pytest.fixture(scope="module")
def ladder(tmp_path_factory):
    root = tmp_path_factory.mktemp("ladder")
    tests = [dict(input="1\n", output="2\n"), dict(input="5\n", output="6\n")]
    put(root / "repo/ascending50/problems/ladder.json",
        json.dumps(dict(rows=[dict(row=dict(id="1/A", time_limit=0.25, official_tests=tests))])))
    put(root / "repo/descending50/problems/new34.json",
        json.dumps(dict(rows=[dict(row=dict(id="2/B", time_limit=0.25, official_tests=tests))])))
    put(root / "repo/leetcode50/problems/ladder.json", json.dumps(dict(problems=[dict(
        slug="add-one", method="f", check="exact", tests=[dict(input=[1], expected=2), dict(input=[5], expected=6)])])))
    put(root / "repo/tools/judge50.py", JUDGE50)
    put(root / "repo/tools/judge_lc.py", JUDGE_LC)
    put(root / "repo/tools/build_leetcode50.py", BUILD_LC)
    bench = root / "repo/descending/bench"
    put(bench / "run.py", BENCH)
    put(bench / "problems/05-10D/meta.json", json.dumps(dict(time_limit_s=1)))
    put(bench / "problems/05-10D/gen_max.py", "print(7)\n")
    # easy ladder, problem 1/A: a pass, a wrong answer, a crash, a slow one, and runs that must be left out
    run(root, "s1", "easy", "1A", "1/A", PY_OK, "PASS", cf_judge("AC"))
    run(root, "s2", "easy", "1A", "1/A", PY_WRONG, "FAIL", cf_judge("WA"))
    run(root, "s3", "easy", "1A", "1/A", PY_CRASH, "FAIL", cf_judge("RE"))
    run(root, "s4", "easy", "1A", "1/A", PY_SLOW, "TOO-SLOW", cf_judge("TLE", max_time=1.0))
    run(root, "s5", "easy", "1A", "1/A", PY_WRONG + "\n", "FAIL", cf_judge("WA"))  # same program: kept once
    run(root, "s6", "easy", "1A", "1/A", PY_WRONG, "FAIL", cf_judge("WA"), finish="length")
    run(root, "s7", "easy", "1A", "1/A", "print(0)\n", "FAIL", cf_judge("WA"))
    run(root, "s8", "easy", "1A", "1/A", "print(1)\n", "FAIL", cf_judge("WA"), answered_model="another")
    put(root / "out/records.json", json.dumps([dict(setting="s7", ladder="easy", pid="1/A", status="untested-cap")]))
    # hard ladder, problem 2/B (C++): a pass and a compile error
    run(root, "s1", "hard-new", "2B", "2/B", CPP_OK, "PASS", cf_judge("AC"))
    run(root, "s2", "hard-new", "2B", "2/B", CPP_BAD, "COMPILE-ERROR")
    put(root / "runs/s2/hard-new/2B/compile.log", "sol.cpp:1: error: 'undefined_name' was not declared")
    # LeetCode: a pass and a wrong answer
    lc = dict(time_limit_s=2.0, seconds=0.01, tests=2)
    run(root, "s1", "leetcode", "add-one", "add-one", LC_OK, "PASS", dict(lc, verdict="PASS", right=2))
    run(root, "s2", "leetcode", "add-one", "add-one", LC_WRONG, "FAIL", dict(lc, verdict="FAIL", right=0))
    # older 16-rung ladder: rung 5 (10/D), from the ladder runs and from an earlier arm on another machine
    run(root, "s1", "hard-old", "05", "rung05", CPP_OK, "BENCH")
    put(root / "runs/s1/hard-old.bench.log", "| s1 | 5 | 05-10D | WITHIN-LIMITS(0.01s) | 0.01s < 1.0s limit |\n")
    laptop = root / "laptop"
    put(laptop / "desc/rung05.cpp", CPP_OK.replace("n + 1", "n + 2"))
    put(laptop / "desc/rung05.trace.json", json.dumps(dict(served_model="model-old", effort="max")))
    put(laptop / "desc_bench.log", "| desc | 5 | 05-10D | WRONG-ANSWER | samples: block 01.in differs |\n")
    return root


def test_labels_follow_the_stated_rules():
    assert cr.label_cf(cf_judge("AC", 0.1), "PASS") == ("PASS", "all tests passed")
    assert cr.label_cf(cf_judge("AC", 0.2), "PASS") is None  # within 30% of the limit
    assert cr.label_cf(cf_judge("TLE", 0.6), "TOO-SLOW") == ("FAIL", "time limit exceeded")
    assert cr.label_cf(cf_judge("TLE", 0.4), "TOO-SLOW") is None  # slower than the limit, but under twice it
    assert cr.label_cf(cf_judge("MLE"), "FAIL") is None
    assert cr.label_cf(None, "COMPILE-ERROR", "fatal error: bits/x.h: No such file or directory") is None
    assert cr.label_cf(None, "COMPILE-ERROR", "error: expected ';'") == ("FAIL", "compile error")
    assert cr.label_lc(dict(verdict="TOO-SLOW", right=2, seconds=5, time_limit_s=2)) == ("FAIL", "time limit exceeded")
    assert cr.label_lc(dict(verdict="TOO-SLOW", right=None, seconds=5, time_limit_s=2)) is None
    assert cr.label_lc(dict(verdict="PASS", right=2, seconds=1.9, time_limit_s=2)) is None
    bench = cr.parse_bench("| a | 3 | x | EXCEEDS-LIMITS(9s) | 9.0s > 2.0s limit |\n| a | 4 | y | WRONG-ANSWER | rc=-6 |\n"
                           "| a | 6 | z | WRONG-ANSWER | [COMPILE ERROR] bad |\n| a | 7 | w | ORACLE-AGREES(5) | ok |")
    assert cr.label_bench(bench[3]) == ("FAIL", "time limit exceeded")
    assert cr.label_bench(bench[4]) == ("FAIL", "runtime error")
    assert cr.label_bench(bench[6]) == ("FAIL", "compile error")
    assert cr.label_bench(bench[7]) is None and cr.label_bench(None) is None


def test_inventory_leaves_out_untested_runs(ladder):
    rows = cr.inventory(ladder, ladder / "laptop")
    easy = {r["setting"] for r in rows if r["ladder"] == "easy"}
    assert easy == {"s1", "s2", "s3", "s4", "s5"}  # cut off (s6), marked untested (s7), another model (s8): out
    old = {r["src"]: r["stored"] for r in rows if r["ladder"] == "hard-old"}
    assert old == {"ladder50": ("PASS", "all tests passed"), "laptop16": ("FAIL", "wrong answer")}


def test_select_rerun_and_build(ladder, tmp_path, monkeypatch):
    monkeypatch.setattr(cr, "PY", sys.executable)
    monkeypatch.setattr(cr, "OUT", tmp_path / "code_review.jsonl")
    work = tmp_path / "work"
    args = ["--ladder", str(ladder), "--laptop", str(ladder / "laptop"), "--work", str(work)]
    assert cr.main(["select", *args]) == 0
    cand = json.loads((work / "candidates.json").read_text())
    assert set(cand) == {"easy|1/A", "hard-new|2/B", "leetcode|add-one", "hard-old|10/D"}
    assert len(cand["easy|1/A"]["FAIL"]) == 3  # the copy with a trailing newline is the same program
    assert cr.main(["rerun", *args]) == 0
    res = {(r["problem"], tuple(r["stored"])): r["rerun"]["label"] for r in read_jsonl(work / "rerun.jsonl")}
    assert res[("easy|1/A", ("FAIL", "runtime error"))] == ["FAIL", "runtime error"]
    assert res[("hard-new|2/B", ("FAIL", "compile error"))] == ["FAIL", "compile error"]
    assert res[("hard-old|10/D", ("PASS", "all tests passed"))] == ["PASS", "all tests passed"]
    assert res[("leetcode|add-one", ("FAIL", "wrong answer"))] == ["FAIL", "wrong answer"]
    assert cr.main(["build", *args]) == 0
    items = read_jsonl(tmp_path / "code_review.jsonl")
    assert validate.check_code_review(items) == [] and validate.check_statements(items, "/golden/statements.json") == []
    assert validate.check_balance(items) == []
    for i in items:
        ref = i["prompt_ref"]
        assert i["prompt"] is None
        assert ref["sha256"] == sha(f"Task text of {'rung05' if ref['ladder'] == 'hard-old' else ref['problem']}.")
        shown = i.get("answer") or i["answer_a"] + i["answer_b"]
        assert "verified" not in shown
    statements = json.loads((work / "statements.json").read_text())
    assert set(statements) == {i["prompt_ref"]["key"] for i in items}


def test_slow_program_is_a_clear_time_limit_failure(ladder, tmp_path, monkeypatch):
    monkeypatch.setattr(cr, "PY", sys.executable)
    pools = cr.Pools(ladder)
    r = dict(ladder="easy", pid="1/A", detail="time limit exceeded", sol=str(ladder / "runs/s4/easy/1A/sol.py"))
    out = cr.rerun_cf(pools, r, PY_SLOW, "python3", tmp_path)
    assert out["label"] == ("FAIL", "time limit exceeded") and out["cpu_max"] > 2 * 0.25


def test_host_failures_are_not_labels():
    assert cr.host_dependent("python3", 1, "Traceback\nModuleNotFoundError: No module named 'numpy'")
    assert not cr.host_dependent("python3", 1, "Traceback\nValueError: crash")
    assert cr.host_dependent("cpp17", -11, "")


def test_pairs_are_balanced_and_hashes_follow_a_swap():
    items = [dict(id=f"p{k}", format="pairwise", gold="A", answer_a=f"good{k}", answer_b=f"bad{k}",
                  shown_sha256=dict(a=sha(f"good{k}"), b=sha(f"bad{k}"))) for k in range(5)]
    cr.balance_pairs(items)
    assert sum(i["gold"] == "A" for i in items) == 3
    assert all(i["shown_sha256"] == dict(a=sha(i["answer_a"]), b=sha(i["answer_b"])) for i in items)
    assert cr.family("claude-opus-5-5") == "opus" and cr.family("") == "unknown"
    assert cr.url("leetcode", "two-sum").endswith("/two-sum/") and cr.url("easy", "1/A").endswith("/1/A")
