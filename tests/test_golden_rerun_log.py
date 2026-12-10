"""The log of the second run of the code-review programs: its lines are sorted into outcomes by the stated rules, the
committed summary equals the committed log, every pointwise item is backed by a line, and the unit that runs a program
is sandboxed."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "golden"))
import code_review as cr  # noqa: E402
import rerun_log  # noqa: E402
import validate  # noqa: E402
from common import read_jsonl  # noqa: E402

LOG = read_jsonl(rerun_log.LOG)
PASS, WRONG = ["PASS", "all tests passed"], ["FAIL", "wrong answer"]


def line(problem, stored, **rerun):
    return dict(sol="/x/sol.py", problem=problem, stored=stored, rerun=rerun)


@pytest.mark.parametrize("res, want", [
    (line("easy|1/A", PASS, label=PASS), ("stored label", None)),
    (line("easy|1/A", PASS, label=WRONG), ("opposite label", None)),
    (line("easy|1/A", WRONG, label=["FAIL", "runtime error"]), ("other failure kind", None)),
    (line("leetcode|x", WRONG, label=["FAIL", "runtime error"]), ("stored label", None)),  # stored without its kind
    (line("hard-old|10/D", PASS, label=None, v="SAMPLES-PASS"), ("no definite label", "samples only")),
    (line("easy|1/A", ["FAIL", "runtime error"], label=None, exit=1,
          stderr="ModuleNotFoundError: No module named 'numpy'"), ("no definite label", "missing module")),
    (line("leetcode|x", WRONG, label=None, exceptions=["ImportError"]), ("no definite label", "missing module")),
    (line("hard-new|2/B", ["FAIL", "runtime error"], label=None, exit=-11, stderr=""),
     ("no definite label", "stack limit")),
    (line("hard-new|2/B", PASS, label=None, cpu_max=1.5, TL=2.0), ("no definite label", "time inside the margin")),
    (line("easy|1/A", PASS, label=None, error="sandbox limit: timeout"), ("no definite label", "sandbox limit")),
    (line("easy|1/A", PASS, label=None, error="scorer wrote no result"),
     ("no definite label", "scorer gave no result")),
])
def test_lines_are_sorted_into_outcomes(res, want):
    assert rerun_log.classify(res) == want


def test_what_ran_names_the_scorer():
    assert "judge50.py" in rerun_log.what_ran(line("easy|1/A", PASS))
    assert "judge_lc.py" in rerun_log.what_ran(line("leetcode|x", WRONG))
    assert "oracle" in rerun_log.what_ran(line("hard-old|10/D", PASS))
    slow = ["FAIL", "time limit exceeded"]
    assert rerun_log.what_ran(line("hard-old|10/D", slow)) == rerun_log.RAN["bench-time"]
    assert rerun_log.what_ran(line("hard-new|2/B", slow)) == rerun_log.RAN["cf-time"]


def test_program_paths_lose_the_host_folders(tmp_path):
    ladder, laptop = tmp_path / "ladder", tmp_path / "arms"
    assert rerun_log.program_path(str(ladder / "runs/s1/easy/1A/sol.py"), ladder, laptop) == "runs/s1/easy/1A/sol.py"
    assert rerun_log.program_path(str(laptop / "desc/rung05.cpp"), ladder, laptop) == "older-arms/desc/rung05.cpp"


def test_unit_is_sandboxed_and_runs_one_program(tmp_path, monkeypatch):
    a = argparse.Namespace(ladder=tmp_path / "ladder", laptop=None, work=[tmp_path / "work"], ladders="easy",
                           hide=[str(tmp_path)], no_access=[str(tmp_path / "secrets")])
    monkeypatch.setattr(rerun_log.getpass, "getuser", lambda: "runner")
    cmd = rerun_log.unit_command(a, "/usr/bin/python3")
    props = {c.split("=", 1)[1] for c in cmd if c.startswith("--property=")}
    assert {"PrivateNetwork=yes", "ProtectHome=yes", "ProtectSystem=strict", "PrivateTmp=yes", "NoNewPrivileges=yes",
            "MemoryMax=4G", "RuntimeMaxSec=3600", "Nice=10", "CPUQuota=100%"} <= props
    assert f"BindPaths={tmp_path / 'work'}" in props and f"TemporaryFileSystem={tmp_path}:ro" in props
    assert f"InaccessiblePaths=-{tmp_path / 'secrets'}" in props and f"BindReadOnlyPaths={ROOT}" in props
    assert "User=runner" in props
    assert cmd[cmd.index("--limit") + 1] == "1" and cmd[cmd.index("--ladders") + 1] == "easy"


def test_rerun_stage_stops_at_the_limit_and_takes_the_ladders_named(tmp_path, monkeypatch):
    def program(lad, name):
        (tmp_path / lad).mkdir(exist_ok=True)
        (tmp_path / lad / name).write_text("print(1)\n")
        return str(tmp_path / lad / name)

    def row(lad, name, gold, detail):
        return dict(sol=program(lad, name), gold=gold, detail=detail, ladder=lad, setting="s")

    cand = {f"{lad}|p": dict(FAIL=[row(lad, "f.py", "FAIL", "wrong answer")],
                             PASS=[row(lad, "p.py", "PASS", "all tests passed")]) for lad in ("easy", "hard-new")}
    (tmp_path / "candidates.json").write_text(json.dumps(cand))
    monkeypatch.setattr(cr, "Pools", lambda ladder: None)
    monkeypatch.setattr(cr, "rerun_cf", lambda pools, r, code, lang, tmp: dict(label=(r["gold"], r["detail"])))
    monkeypatch.setattr(cr, "tool_version", lambda lang: "python 3.x")
    assert cr.main(["rerun", "--ladder", "/x", "--work", str(tmp_path), "--limit", "1", "--ladders", "hard-new"]) == 4
    assert json.loads((tmp_path / "current.json").read_text())["sol"] == program("hard-new", "f.py")
    assert cr.main(["rerun", "--ladder", "/x", "--work", str(tmp_path), "--limit", "1", "--ladders", "hard-new"]) == 0
    rows = read_jsonl(tmp_path / "rerun.jsonl")
    assert [r["sol"] for r in rows] == [program("hard-new", "f.py"), program("hard-new", "p.py")]
    assert all(r["ran_with"] == "python 3.x" and r["seconds"] >= 0 for r in rows)


def test_run_logs_a_program_stopped_by_a_cap(tmp_path, monkeypatch, capsys):
    """A unit that a cap stops leaves no line: the driver writes one without a label. A unit that cannot start, or a
    second stop on the same program, ends the run with an error."""
    entry = dict(sol="/x/a.py", problem="easy|1/A", stored=PASS)
    (tmp_path / "current.json").write_text(json.dumps(entry))
    results = iter([(1, "Finished with result: timeout"), (0, "")])
    monkeypatch.setattr(rerun_log, "unit_command", lambda a, python: ["true"])
    monkeypatch.setattr(rerun_log.subprocess, "run", lambda *a, **kw: argparse.Namespace(
        **dict(zip(("returncode", "stderr"), next(results))), stdout=""))
    a = argparse.Namespace(work=[tmp_path], python="python3")
    assert rerun_log.run(a) == 0
    row = json.loads((tmp_path / "rerun.jsonl").read_text())
    assert row["rerun"] == dict(label=None, error="sandbox limit: timeout")
    assert rerun_log.classify(row) == ("no definite label", "sandbox limit")
    results = iter([(1, "Finished with result: timeout")])
    assert rerun_log.run(a) == 1  # the same program again: not logged twice
    results = iter([(1, "Failed to start transient service unit")])
    (tmp_path / "rerun.jsonl").unlink()
    assert rerun_log.run(a) == 1 and not (tmp_path / "rerun.jsonl").exists()
    assert "did not run" in capsys.readouterr().err


def test_write_turns_work_folders_into_the_log_and_its_summary(tmp_path, monkeypatch, capsys):
    ladder, work = tmp_path / "ladder", tmp_path / "work"
    sols = [ladder / "runs" / "s1" / "easy" / "1A" / name for name in ("f.py", "p.py", "q.py")]
    sols[0].parent.mkdir(parents=True)
    for s in sols:
        s.write_text(f"print('{s.name}')\n")
    work.mkdir()
    cand = {"easy|1/A": dict(FAIL=[dict(sol=str(sols[0]))], PASS=[dict(sol=str(sols[1])), dict(sol=str(sols[2]))])}
    (work / "candidates.json").write_text(json.dumps(cand))
    scratch = "/tmp/golden-cr-ab12/sol.py"
    done = [dict(sol=str(sols[1]), problem="easy|1/A", stored=PASS, rerun=dict(label=PASS, cpu_max=0.1), seconds=2.5,
                 ran_with="python 3.11.1"),
            dict(sol=str(sols[0]), problem="easy|1/A", stored=["FAIL", "runtime error"], seconds=1.0,
                 ran_with="python 3.11.1", rerun=dict(label=None, exit=1, stderr=f'File "{scratch}"\nModuleNotFoundError: x'))]
    (work / "rerun.jsonl").write_text("".join(json.dumps(r) + "\n" for r in done))
    shown = dict(id="cr-pt-easy-1A-pass1", format="pointwise", upstream_id=f"easy/1/A/{cr.sha(sols[1].read_text())[:12]}")
    (tmp_path / "items.jsonl").write_text(json.dumps(shown) + "\n")
    monkeypatch.setattr(cr, "OUT", tmp_path / "items.jsonl")
    monkeypatch.setattr(rerun_log, "LOG", tmp_path / "log.jsonl")
    monkeypatch.setattr(rerun_log, "SUMMARY", tmp_path / "summary.json")
    assert rerun_log.main(["write", "--ladder", str(ladder), "--work", str(work)]) == 0
    log = read_jsonl(tmp_path / "log.jsonl")
    assert [r["program"] for r in log] == ["runs/s1/easy/1A/f.py", "runs/s1/easy/1A/p.py"]  # the order of the candidates
    assert [r["item"] for r in log] == [None, "cr-pt-easy-1A-pass1"] and log[1]["id"] == shown["upstream_id"]
    assert log[0]["reason"] == "missing module" and log[0]["facts"]["stderr"].startswith('File "sol.py"')
    s = json.loads((tmp_path / "summary.json").read_text())
    assert s["programs"] == 2 and s["outcome"]["stored label"] == 1 and s["no_definite_label"] == {"missing module": 1}
    assert s["items_shown"] == 1 and s["seconds"] == 4 and s["ran_with"] == ["python 3.11.1"]
    assert "2 programs" in capsys.readouterr().out


# ---------------------------------------------------------------- the committed log

def test_committed_summary_equals_the_committed_log():
    assert json.loads(rerun_log.SUMMARY.read_text()) == rerun_log.summary(LOG)
    s = rerun_log.summary(LOG)
    assert sum(s["outcome"].values()) == s["programs"] == len({r["id"] for r in LOG})
    assert sum(s["no_definite_label"].values()) == s["outcome"]["no definite label"]


def test_every_pointwise_item_is_a_program_whose_second_run_gave_the_stored_label():
    items = [i for i in read_jsonl(cr.OUT) if i["format"] == "pointwise"]
    by_id = {r["id"]: r for r in LOG}
    for i in items:
        r = by_id[i["upstream_id"]]
        assert r["item"] == i["id"] and r["outcome"] == "stored label", i["id"]
        assert r["rerun"] == [i["gold"], i["gold_detail"] if i["gold"] == "FAIL" else "all tests passed"], i["id"]
        assert r["language"] == i["language"]
    assert sum(1 for r in LOG if r["item"]) == len(items)


def test_committed_log_lines_are_complete_and_name_no_host_folder():
    for r in LOG:
        assert r["outcome"] in rerun_log.OUTCOMES and (r["reason"] is None) == (r["outcome"] != "no definite label")
        assert r["ran"] in rerun_log.RAN.values() and r["seconds"] is not None and r["seconds"] >= 0
        assert re.fullmatch(r"(python|g\+\+) [\d.]+", r["ran_with"]), r["ran_with"]
        assert r["ran_with"].startswith("g++") == (r["language"] == "cpp17")
        assert not re.search(r'"/(?:mnt|home|tmp|Users|data)/|/golden-cr-', json.dumps(r)), r["id"]


def test_validator_compares_code_review_labels_with_the_log():
    """validate.py does not run the hidden tests: it holds every code-review item against the log."""
    items = read_jsonl(cr.OUT)
    assert validate.check_rerun_log(items, LOG) == ([], len(items))
    point = next(i for i in items if i["format"] == "pointwise" and i["gold"] == "FAIL")
    pair = next(i for i in items if i["format"] == "pairwise")
    flipped = dict(point, gold="PASS", gold_detail="all tests passed")
    assert "the second run gave" in validate.check_rerun_log([flipped], LOG)[0][0]
    assert "the second run gave" in validate.check_rerun_log([dict(point, shown_sha256="0" * 64)], LOG)[0][0]
    assert "no line that gave the stored label" in validate.check_rerun_log([dict(point, upstream_id="x/y/z")], LOG)[0][0]
    unlabelled = [dict(r, outcome="no definite label") if r["id"] == point["upstream_id"] else r for r in LOG]
    assert "no line that gave the stored label" in validate.check_rerun_log([point], unlabelled)[0][0]
    swapped = dict(pair, gold="B" if pair["gold"] == "A" else "A")
    assert "did not give PASS" in validate.check_rerun_log([swapped], LOG)[0][0]
    assert "did not give PASS" in validate.check_rerun_log([dict(pair, shown_sha256=None)], LOG)[0][0]
