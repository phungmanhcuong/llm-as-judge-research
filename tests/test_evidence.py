"""Assume nothing: every number and verdict word in the docs must equal the committed result files.

tools/evidence.py reads the pages and the result files itself (it does not use tools/gen_docs.py); these tests run its
checks on the committed pages, prove on small made-up pages that each check can fail, and count the numbers in the
diagrams again from the raw files."""

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import evidence  # noqa: E402

PAGES = evidence.pages()
HAND = [ROOT / p for p in evidence.HAND_WRITTEN]
page_id = lambda p: p.relative_to(ROOT).as_posix()  # noqa: E731
V, F, RUN1 = evidence.V, evidence.F, evidence.RUN1


# ---------------------------------------------------------------- the committed pages

@pytest.mark.parametrize("page", PAGES, ids=page_id)
def test_evidence_tables_equal_the_fields_they_name(page):
    problems, _, _ = evidence.check_tables(page)
    assert not problems, problems[:10]


def test_evidence_tables_cover_the_headline_pages():
    """The check above passes on a page without tables, so the pages that carry the results must have them."""
    rows = {page_id(p): evidence.check_tables(p)[1] for p in PAGES}
    assert rows["README.md"] >= 30 and rows["docs/follow-ups.md"] >= 40 and rows["docs/evidence.md"] >= 30, rows
    assert rows["docs/results-format.md"] >= 13 and rows["docs/golden-dataset.md"] >= 15, rows


@pytest.mark.parametrize("page", PAGES, ids=page_id)
def test_verdict_words_equal_the_decision_rule(page):
    problems, _ = evidence.check_verdicts(page)
    assert not problems, problems


def test_every_row_of_the_recheck_shows_its_verdict_word():
    want = evidence.decided()
    shown = {name: evidence.check_verdicts(ROOT / name)[1] for name in ("README.md", "docs/recheck.md", "docs/evidence.md")}
    assert shown == {"README.md": 6, "docs/recheck.md": 2 * len(want), "docs/evidence.md": len(want)}, shown
    assert set(want.values()) <= {"Holds", "Holds in part", "Not reproduced", "Not tested as stated"}


def test_summary_numbers_equal_the_raw_calls():
    problems, n = evidence.check_raw()
    assert not problems, problems
    assert n >= 60


@pytest.mark.parametrize("page", HAND, ids=page_id)
def test_hand_typed_numbers_have_a_source(page):
    problems, _ = evidence.check_traced(page, json.loads(evidence.TRACED.read_text()))
    assert not problems, problems


@pytest.mark.parametrize("page", PAGES, ids=page_id)
def test_diagrams_with_numbers_are_generated(page):
    assert not evidence.mermaid_outside_generated(page)


def test_the_checker_passes_on_the_repository(capsys):
    assert evidence.main() == 0
    out = capsys.readouterr().out
    assert out.strip().endswith("0 problems") and "FAIL" not in out


# ---------------------------------------------------------------- diagram numbers, counted again from the raw files

def lines(path: Path) -> int:
    return sum(1 for line in path.read_text().split("\n") if line.strip())


def ids(path: Path, phase: str) -> set:
    return {r["id"] for r in evidence.calls(path) if r.get("phase") == phase}


def diagrams(page: str) -> str:
    return "\n".join(re.findall(r"```mermaid\n(.*?)```", (ROOT / page).read_text(), re.S))


def test_diagram_numbers_equal_the_raw_files():
    follow, method, golden = diagrams("docs/follow-ups.md"), diagrams("docs/method.md"), diagrams("docs/golden-dataset.md")
    # every follow-up design diagram shows its file's number of calls
    for exp in ("E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"):
        assert f'{lines(F / f"{exp}.jsonl"):,} calls<br/>' in follow, exp
    for exp in ("E9", "E10"):
        rows = evidence.calls(F / f"{exp}.jsonl")
        for phase in ("train", "heldout"):
            assert f'{sum(1 for r in rows if r["phase"] == phase):,} calls"' in follow, (exp, phase)
        assert f'{sum(1 for r in rows if r["phase"] == "attacker")} attacker calls' in follow
    # the pipeline: every committed call file, and the calls that do not count
    files = [*V.glob("*.jsonl"), *F.glob("*.jsonl"), *(F / "per-model").rglob("*.jsonl"), RUN1 / "E9-run1.jsonl"]
    rows = [r for p in files for r in evidence.calls(p)]
    assert f"{len(rows):,} calls in {len(files)} files" in method
    assert f'the call failed: {sum(1 for r in rows if not r["ok"]):,} calls' in method
    # the golden set
    items = evidence.golden_rows()
    pair = sum(1 for i in items if i["format"] == "pairwise")
    assert f"{len(items)} items<br/>{pair} pairwise, {len(items) - pair} pointwise" in golden
    assert f"{2 * pair + len(items) - pair:,} calls per judge" in golden


def test_split_diagram_shows_the_overlaps_of_the_committed_pair_ids():
    """E9 and E10: training pairs, held-out pairs, the re-check and the golden set, from the ids in the raw calls."""
    text = diagrams("docs/follow-ups.md")
    held, recheck = ids(F / "E9.jsonl", "heldout"), {r["id"] for r in evidence.calls(V / "J1.jsonl")}
    gold = {r["upstream_id"] for r in evidence.golden_rows()}
    search = json.loads((F / "E10_search.json").read_text())
    trains = {"E9 run 1": ids(RUN1 / "E9-run1.jsonl", "train"), "E9 rerun": ids(F / "E9.jsonl", "train"),
              **{f"E10 search {k}": set(search[f"s{k}/sonnet"]["train_ids"]) for k in (1, 2, 3)}}
    assert all(set(search[f"s{k}/opus"]["train_ids"]) == trains[f"E10 search {k}"] for k in (1, 2, 3))
    assert set().union(*[set(search[f"s{k}/sonnet"]["train_ids"]) for k in (1, 2, 3)]) == ids(F / "E10.jsonl", "train")
    assert held == ids(RUN1 / "E9-run1.jsonl", "heldout") == ids(F / "E10.jsonl", "heldout") and held <= recheck
    for name, t in trains.items():
        assert f"{name}, training<br/>{len(t)} pairs<br/>{len(t & gold)} golden items" in text, name
        assert not t & held and not t & recheck, name
    names = list(trains)
    assert not any(trains[a] & trains[b] for i, a in enumerate(names) for b in names[i + 1:])
    assert f"held-out pairs: {len(held)}<br/>{len(held & recheck)} of them in the re-check<br/>{len(held & gold)} golden" in text
    assert "shared with held-out: 0<br/>shared with the re-check: 0<br/>shared between training draws: 0" in text
    assert len(trains["E9 run 1"] & gold) == 9 and not trains["E9 rerun"] & gold  # run 1's overlap, the rerun's fix


def test_decision_flowcharts_name_the_rule():
    sys.path.insert(0, str(ROOT / "tools" / "verification"))
    import verdict

    text = diagrams("docs/method.md")
    assert all(f'(["{word}"])' in text for word in verdict.CLASSES)
    assert f"Holm-adjusted p below {verdict.ALPHA}" in text
    assert all(f'(["{status}"])' in text for status in ("not tested", "supported", "refuted", "open"))


def test_row_experiments_name_every_row_and_existing_files():
    import doc_blocks

    assert set(doc_blocks.ROW_EXPERIMENTS) == set(evidence.decided())
    assert all(doc_blocks.file_of(e).is_file() for es in doc_blocks.ROW_EXPERIMENTS.values() for e in es)


# ---------------------------------------------------------------- each check can fail (made-up pages)

@pytest.fixture
def page(tmp_path):
    (tmp_path / "data.json").write_text(json.dumps({"a": {"x": {"rate": 0.153, "n": 300, "p": 0.00002, "ci": [0.1, 0.2]},
                                                          "y": {"rate": -0.007, "n": 299}}, "list": [1, 2, 3]}))
    (tmp_path / "calls.jsonl").write_text("".join(json.dumps(r) + "\n" for r in (
        {"ok": True, "model": "haiku", "phase": "train"}, {"ok": False, "model": "haiku", "phase": "train"},
        {"ok": True, "model": "opus", "phase": "heldout"})))
    (tmp_path / "test_x.py").write_text("LIMIT = 3\n\n\ndef test_real():\n    pass\n")

    def write(*rows, head="| What | Unit | Value | Pairs (n) | Evidence |"):
        p = tmp_path / "page.md"
        p.write_text("\n".join([head, "|" + "---|" * (head.count("|") - 1), *rows]) + "\n")
        return evidence.check_tables(p)[0]

    return write


def test_a_table_that_matches_its_fields_passes(page):
    assert page("| flips | % | 15.3 | 300 | [`data.json#a.x.{rate,n}`](data.json) |",
                "| p | p | < 0.001 | - | [`data.json#a.x.p`](data.json) |",
                "| negative | points | -0.7 | 299 | [`data.json#a.y.rate`](data.json), [`data.json#a.y.n`](data.json) |",
                "| interval | % | 10.0 to 20.0 | - | [`data.json#a.x.ci`](data.json) |",
                "| value and interval | % | 15.3 [10.0, 20.0] | - | [`data.json#a.x.{rate,ci}`](data.json) |",
                "| calls | n | 3 | 1 | [`calls.jsonl#rows()`](calls.jsonl) [`calls.jsonl#rows(ok=false)`](calls.jsonl) |",
                "| sum | n | 599 | 3 | [`data.json#a.*.n@sum`](data.json) [`data.json#list@len`](data.json) |",
                "| test | | - | - | [`test_x.py::test_real`](test_x.py) [`test_x.py::LIMIT`](test_x.py) |") == []


THREE = "| What | Unit | Haiku | Sonnet | Opus | Evidence |"
ACC = "[`j.json#{haiku,sonnet,opus}.acc`](j.json)"


@pytest.fixture
def judges(tmp_path):
    (tmp_path / "j.json").write_text(json.dumps({"haiku": {"acc": 0.906, "n": 100}, "sonnet": {"acc": 0.94, "n": 120},
                                                 "opus": {"acc": 0.949, "n": 80}}))

    def write(*rows, head=THREE):
        p = tmp_path / "page.md"
        p.write_text("\n".join([head, "|" + "---|" * (head.count("|") - 1), *rows]) + "\n")
        return evidence.check_tables(p)[0]

    return write


def test_each_cell_is_checked_against_the_field_of_its_own_column(judges):
    assert judges(f"| right | % | 90.6 | 94.0 | 94.9 | {ACC} |") == []
    swapped = judges(f"| right | % | 94.9 | 94.0 | 90.6 | {ACC} |")  # every number is a value of the row: wrong column
    assert any("94.9 under 'Haiku' is not a value of j.json#haiku.acc" in p for p in swapped)
    assert any("90.6 under 'Opus' is not a value of j.json#opus.acc" in p for p in swapped)
    assert any("j.json#haiku.acc is named but not shown under 'Haiku'" in p for p in swapped)
    gap = judges("| right | % | 90.6 | - | 94.9 | [`j.json#{haiku,opus}.acc`](j.json) |")  # an empty cell is skipped
    assert gap == []
    short = judges("| right | % | 90.6 | 94.0 | 94.9 | [`j.json#{haiku,opus}.acc`](j.json) |")
    assert any("2 fields named for 3 value cells" in p for p in short)


def test_a_value_is_accepted_only_in_the_unit_of_its_row_or_column(judges):
    wrong = judges(f"| right | % | 0.906 | 94.0 | 94.9 | {ACC} |")  # 100 times too small for a percent
    assert any("0.906 under 'Haiku' is not a value of j.json#haiku.acc in the unit '%'" in p for p in wrong)
    assert judges(f"| right | share of 1 | 0.906 | 0.94 | 0.949 | {ACC} |") == []
    assert any("90.6 under 'Haiku'" in p for p in judges(f"| right | share of 1 | 90.6 | 0.94 | 0.949 | {ACC} |"))
    by_header = "| What | Right (%) | Calls (n) | Evidence |"
    assert judges("| haiku | 90.6 | 100 | [`j.json#haiku.{acc,n}`](j.json) |", head=by_header) == []
    assert any("0.906 under 'Right (%)'" in p
               for p in judges("| haiku | 0.906 | 100 | [`j.json#haiku.{acc,n}`](j.json) |", head=by_header))
    no_unit = judges("| haiku | 90.6 | [`j.json#haiku.acc`](j.json) |", head="| What | Value | Evidence |")
    assert any("column 'Value' has no unit" in p for p in no_unit)
    assert evidence.shown_as(0.906, "%") == {"91", "90.6", "90.60"} and "0.906" in evidence.shown_as(0.906, "share")
    assert evidence.shown_as(300, "n") == {"300"} and evidence.shown_as(0.5, "points") == {"50", "50.0", "50.00"}


def test_a_total_row_without_evidence_must_be_the_sum_of_its_column(judges):
    head = "| What | Calls (n) | Evidence |"
    rows = ["| haiku | 100 | [`j.json#haiku.n`](j.json) |", "| sonnet | 120 | [`j.json#sonnet.n`](j.json) |"]
    assert judges(*rows, "| **All** | **220** | |", head=head) == []
    assert judges(*rows, "| **All** | | |", head=head) == []
    wrong = judges(*rows, "| **All** | **230** | |", head=head)
    assert any("230 in a row without evidence is not the sum of the column above" in p for p in wrong)


@pytest.mark.parametrize("row, phrase", [
    ("| flips | % | 15.8 | 300 | [`data.json#a.x.{rate,n}`](data.json) |", "15.8 under 'Value' is not a value"),
    ("| flips | % | +0.7 | 299 | [`data.json#a.y.{rate,n}`](data.json) |", "0.7 under 'Value' is not a value"),  # the sign matters
    ("| flips | % | 15.3 | - | [`data.json#a.x.{rate,n}`](data.json) |", "a.x.n is named but not shown"),
    ("| flips | % | 15.3 | - | [`data.json#a.x.rates`](data.json) |", "cannot be read"),
    ("| flips | % | 15.3 | - | [`data.json#a.x.rate`](missing.json) |", "the link does not lead to data.json"),
    ("| flips | % | 15.3 | - | [`other.json#a.x.rate`](data.json) |", "the link does not lead to other.json"),
    ("| flips | | - | - | [`test_x.py::test_gone`](test_x.py) |", "no such test or function"),
    ("| flips | % | 15.3 | - | see the results |", "evidence cell without a reference"),
    ("| flips | 15.3 | [`data.json#a.x.rate`](data.json) |", "3 cells under 5 headers"),
    ("| calls | n | 4 | - | [`calls.jsonl#rows()`](calls.jsonl) |", "4 under 'Value' is not a value"),
    ("| none | n | 1 | - | [`data.json#a.x`](data.json) [`data.json#a.z`](data.json) |", "cannot be read"),
    ("| flips | % | 0.153 | 300 | [`data.json#a.x.{rate,n}`](data.json) |", "0.153 under 'Value' is not a value"),
])
def test_a_wrong_number_or_a_broken_reference_is_reported(page, row, phrase):
    problems = page(row)
    assert any(phrase in p for p in problems), problems


def test_renderings_and_references():
    assert evidence.renderings(0.0441) >= {"4.4", "4", "0.04", "0.044"} and "5" not in evidence.renderings(0.0441)
    assert evidence.renderings(-0.325) >= {"-32.5", "-0.33"} or "-0.32" in evidence.renderings(-0.325)
    assert evidence.renderings(300) == {"300"} and evidence.renderings(True) == set() and evidence.renderings("x") == set()
    assert "0.001" in evidence.renderings(0.00002) and "0.0001" in evidence.renderings(0.00002)
    assert evidence.renderings(4.588) >= {"4.6", "4.59", "5"}
    assert evidence.norm("+1,050") == "1050" and evidence.norm("-0.0") == "0.0" and evidence.norm("-2.5") == "-2.5"
    assert evidence.expand("a.{x,y}.b/{1,2}") == ["a.x.b/1", "a.x.b/2", "a.y.b/1", "a.y.b/2"]
    assert evidence.numbers({"a": [1, 2.5, "x", True, None, {"b": 3}]}) == [1, 2.5, 3]


def test_verdict_tables_and_hand_written_diagrams(tmp_path, monkeypatch):
    monkeypatch.setattr(evidence, "decided", lambda: {"A1": "Holds", "A2, D4": "Holds in part"})
    p = tmp_path / "recheck.md"
    p.write_text("| Rows | Claim | Verdict |\n|---|---|---|\n| [A1](#a1) | c | ✅ Holds |\n| A2, D4 | c | Holds |\n"
                 "| Z9 | c | Holds |\n\n### A1\n\n❌ **Not reproduced**\n\n```mermaid\nflowchart LR\n    A[\"12 calls\"]\n```\n")
    problems, n = evidence.check_verdicts(p)
    assert n == 4 and len(problems) == 3
    assert any("A2, D4 shows 'Holds', the decision rule gives 'Holds in part'" in x for x in problems)
    assert any("'Z9' is not a row" in x for x in problems) and any("heading A1" in x for x in problems)
    assert len(evidence.mermaid_outside_generated(p)) == 1
    p.write_text("<!-- Generated by tools/gen_docs.py. -->\n```mermaid\nflowchart LR\n    A[\"12 calls\"]\n```\n")
    assert evidence.mermaid_outside_generated(p) == []


def traced(tmp_path, monkeypatch, text, registry, script="LIMIT = 80\n"):
    monkeypatch.setattr(evidence, "ROOT", tmp_path)
    (tmp_path / "page.md").write_text(text)
    (tmp_path / "data.json").write_text(json.dumps({"n": 67, "rate": 0.906}))
    (tmp_path / "script.py").write_text(script)
    return evidence.check_traced(tmp_path / "page.md", registry)[0]


def test_hand_typed_numbers_are_traced_or_reported(tmp_path, monkeypatch):
    text = ("# Page\n\nOf the 67 papers, 90.6% hold; the first 80 pairs (row A12, `x = 5`, 2026-12-09, GPT-4o) count. "
            "An old test found 3 cases.\n\n<!-- b:start -->\n<!-- Generated by x. -->\n44 here\n<!-- b:end -->\n"
            "\n| A | Value | Evidence |\n|---|---|---|\n| a | 67 | [`data.json#n`](data.json) |\n")
    ok = {"page.md": [{"text": "Of the 67 papers, 90.6% hold", "kind": "data", "ref": ["data.json#n", "data.json#rate"]},
                      {"text": "the first 80 pairs", "kind": "design", "source": "script.py", "find": ["LIMIT = 80"]},
                      {"text": "found 3 cases", "kind": "unverified", "why": "data not published"}]}
    assert traced(tmp_path, monkeypatch, text, ok) == []
    assert any("numbers without evidence" in p and "67" in p for p in traced(tmp_path, monkeypatch, text, {}))
    changed = traced(tmp_path, monkeypatch, text.replace("67 papers", "68 papers"), ok)
    assert any("registered phrase not on the page" in p for p in changed) and any("68" in p for p in changed)
    bad = json.loads(json.dumps(ok))
    bad["page.md"][0]["ref"] = "data.json#rate"
    bad["page.md"][1]["find"] = ["LIMIT = 81"]
    del bad["page.md"][2]["why"]
    problems = traced(tmp_path, monkeypatch, text, bad)
    assert any("67 in" in p and "is not a value of" in p for p in problems)
    assert any("'LIMIT = 81' not found in script.py" in p for p in problems)
    assert any("unverified phrase without a reason" in p for p in problems)
    empty = json.loads(json.dumps(ok))
    empty["page.md"][1]["find"] = []  # an empty find list checked nothing and passed
    assert any("an empty find list or an empty string checks nothing" in p
               for p in traced(tmp_path, monkeypatch, text, empty))
    empty["page.md"][1]["find"] = ["LIMIT = 80", ""]  # an empty string is found in every file
    assert any("an empty string checks nothing" in p for p in traced(tmp_path, monkeypatch, text, empty))
    inside = json.loads(json.dumps(ok))
    inside["page.md"][1] = {"text": "the first 80 pairs", "kind": "design", "source": "script.py"}  # finds "80"
    assert traced(tmp_path, monkeypatch, text, inside) == []
    other = "LIMIT = 1800\nRATE = 2.80\nN = 80,000\n"  # 80 only inside other numbers
    assert any("'80' not found in script.py" in p for p in traced(tmp_path, monkeypatch, text, inside, script=other))
    hundredfold = json.loads(json.dumps(ok))  # a share with a percent sign is checked as a percent
    assert any("0.906 in" in p for p in traced(tmp_path, monkeypatch, text.replace("90.6% hold", "0.906% hold"),
               {"page.md": [dict(ok["page.md"][0], text="Of the 67 papers, 0.906% hold")] + hundredfold["page.md"][1:]}))
    part = {"page.md": [{"text": "7 papers", "kind": "unverified", "why": "x"}] + ok["page.md"][1:]}
    assert any("registered phrase not on the page: '7 papers'" in p for p in traced(tmp_path, monkeypatch, text, part))
    for entry, phrase in (({"ref": "data.json#gone"}, "cannot be read"), ({"source": "gone.py"}, "source missing")):
        reg = {"page.md": [dict(ok["page.md"][0], **entry) if "ref" in entry else
                           {"text": "the first 80 pairs", "kind": "design", **entry}]}
        assert any(phrase in p for p in traced(tmp_path, monkeypatch, text, reg))


def test_computed_counts_and_the_registry_file():
    assert evidence.COMPUTED["run1_training_pairs"]() == 16 and evidence.COMPUTED["run1_training_golden"]() == 9
    assert evidence.COMPUTED["recheck_calls"]() == sum(lines(p) for p in V.glob("*.jsonl"))
    registry = json.loads(evidence.TRACED.read_text())
    assert set(registry) <= {"*", *evidence.HAND_WRITTEN}
    kinds = {e["kind"] for entries in registry.values() for e in entries}
    assert kinds <= {"data", "design", "report", "paper", "convention", "unverified"}
    unverified = [e["text"] for entries in registry.values() for e in entries if e["kind"] == "unverified"]
    page = (ROOT / "docs" / "evidence.md").read_text()
    assert unverified and all(text.replace('|', '/') in page for text in unverified)  # every unverified number is listed for the reader


def test_a_failing_raw_check_is_reported(monkeypatch):
    monkeypatch.setattr(evidence, "RAW_CHECKS", [("made up", evidence.S, "J1_vote.majority3", ("pooled",), "%", (),
                                                  lambda j: 0.5)])
    problems, n = evidence.check_raw()
    assert n == 1 and "the raw calls give 0.5000" in problems[0]


def test_main_reports_problems(monkeypatch, capsys, tmp_path):
    bad = tmp_path / "bad.md"
    bad.write_text("| A | Value | Evidence |\n|---|---|---|\n| a | 1 | nothing |\n")
    monkeypatch.setattr(evidence, "pages", lambda: [bad])
    monkeypatch.setattr(evidence, "ROOT", tmp_path)
    monkeypatch.setattr(evidence, "check_raw", lambda: (["raw differs"], 1))
    monkeypatch.setattr(evidence, "decided", lambda: {})
    assert evidence.main() == 1
    out = capsys.readouterr().out
    assert "FAIL bad.md" in out and "raw differs" in out and out.strip().endswith("3 problems")
