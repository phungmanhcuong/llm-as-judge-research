"""analyze.py on the committed raw results must reproduce the committed summary.json. MT-Bench human votes are not in
the repo (downloaded data), so the run is told to skip the sections built from them (without that it stops), and the
intervals of J5 and J9 (drawn from the shared generator after the MT-Bench ones) are compared without their bootstrap
fields."""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "verification"))
import analyze  # noqa: E402

RES = ROOT / "reports" / "2026-12-verification" / "results"
NEEDS_MTBENCH = {"J2_mtbench", "J2_human_human", "J2_family_bias", "A1_zheng_data", "A5_gpt4_judge_family",
                 "B15_empirical"}


def strip_ci(x):
    if isinstance(x, dict):
        return {k: strip_ci(v) for k, v in x.items() if k != "ci"}
    return x


def test_analyze_reproduces_the_committed_summary(tmp_path, monkeypatch):
    out = tmp_path / "results"
    out.mkdir()
    for p in RES.glob("*.jsonl"):
        shutil.copy(p, out)
    monkeypatch.chdir(tmp_path)  # no data/: the MT-Bench sections are skipped, and the summary says which
    got = json.loads(json.dumps(analyze.main(out, skip_missing_data=True)))
    assert set(got["skipped_no_data"]) == NEEDS_MTBENCH and not NEEDS_MTBENCH & set(got)
    assert "J2_family" not in got["exact"]  # built from the same votes
    want = json.loads((RES / "summary.json").read_text())
    for key in sorted(set(want) - NEEDS_MTBENCH):
        if key == "exact":  # J2_family is built from the MT-Bench votes
            assert {k: v for k, v in got[key].items() if k != "J2_family"} == {
                k: v for k, v in want[key].items() if k != "J2_family"}
        elif key in ("J5_anchoring", "J9_k"):
            assert strip_ci(got[key]) == strip_ci(want[key]), key
        else:
            assert got[key] == want[key], key


def test_analyze_stops_when_the_votes_it_needs_are_missing(tmp_path, monkeypatch):
    out = tmp_path / "results"
    out.mkdir()
    shutil.copy(RES / "J2.jsonl", out)
    monkeypatch.chdir(tmp_path)
    try:
        analyze.main(out)
    except FileNotFoundError as e:
        assert "mtbench_human.jsonl is missing" in str(e) and "J2_mtbench" in str(e) and "fetch_data.py" in str(e)
    else:
        raise AssertionError("a run without the MT-Bench votes must stop, not write empty sections")
    assert not (out / "summary.json").exists()
