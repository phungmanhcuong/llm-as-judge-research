"""The docs must not drift from the data: links resolve, generated pages equal what tools/gen_docs.py builds now,
prose stays readable, and nothing private is published. The numbers themselves are checked in test_evidence.py."""

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gen_docs  # noqa: E402

GUIDES = [ROOT / p for p in ("README.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md", "sources.md")]
GUIDES += sorted((ROOT / "docs").glob("*.md"))
PAGES = GUIDES + sorted((ROOT / "reports").rglob("*.md"))


def anchors(page: Path) -> set[str]:
    text = page.read_text()
    heads = re.findall(r"^#+ (.+)$", text, re.M)
    return {re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-") for h in heads}


def prose(page: Path):
    """(line number, line) for lines outside code blocks, tables and HTML."""
    fence = False
    for i, line in enumerate(page.read_text().splitlines(), 1):
        if line.startswith("```"):
            fence = not fence
            continue
        if not fence and not line.lstrip().startswith(("|", "<")):
            yield i, line


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_links_and_images_resolve(page):
    text = re.sub(r"```.*?```", "", page.read_text(), flags=re.S)
    targets = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:src|srcset|href)="([^"]+)"', text)
    for t in targets:
        if t.startswith(("http://", "https://", "mailto:")):
            continue
        path, _, frag = t.partition("#")
        target = (page.parent / path).resolve() if path else page
        assert target.exists(), f"{page.name}: broken link {t}"
        if frag and target.suffix == ".md":
            assert frag in anchors(target), f"{page.name}: no anchor #{frag} in {target.name}"


@pytest.mark.parametrize("path", list(gen_docs.outputs()), ids=lambda p: p.relative_to(ROOT).as_posix())
def test_generated_docs_are_up_to_date(path):
    assert path.read_text() == gen_docs.outputs()[path], f"run: python3 tools/gen_docs.py ({path.name})"


@pytest.mark.parametrize("page", GUIDES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_prose_lines_fit_120_characters(page):
    long = [n for n, line in prose(page) if len(line) > 120]
    assert not long, f"{page.name}: lines over 120 characters: {long[:10]}"


def test_every_cited_paper_is_in_sources():
    facts = json.loads((ROOT / "reports/2026-12-deep-research/facts.json").read_text())
    cited = {i for r in facts["biases"] + facts["techniques"] for i in re.findall(r"\d{4}\.\d{4,5}", r[3])}
    listed = set(re.findall(r"arxiv\.org/abs/(\d{4}\.\d{4,5})", (ROOT / "sources.md").read_text()))
    assert cited and cited == listed, f"missing: {sorted(cited - listed)}, extra: {sorted(listed - cited)}"


PRIVATE = re.compile(
    r"mcphung|cassandra\.phung|@gmail\.com|claude\.ai/(?:artifact|code)|gemini\.google\.com/u/\d/app"
    r"|ec2-user|/etc/desk|\bsk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|glpat-[A-Za-z0-9_-]{10,}|AKIA[0-9A-Z]{16}"
    r"|\b(?:LOG|CORE|VER|DESK)-\d+\b",
    re.I,
)
TEXT = [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts and p.suffix in
        {".md", ".py", ".sh", ".js", ".json", ".jsonl", ".html", ".tsv", ".txt", ".log", ".yml", ".svg", ""}]


HOME = re.compile(r"/Users/[A-Za-z]")  # a macOS home folder; case-sensitive, so API routes like /users/:id pass


def test_no_private_terms():
    hits = []
    for p in TEXT:
        if p.name == "test_docs.py":
            continue
        text = p.read_text(errors="ignore")
        for m in [*PRIVATE.finditer(text), *HOME.finditer(text)]:
            hits.append(f"{p.relative_to(ROOT)}: {m.group(0)}")
    assert not hits, hits[:20]


def test_mermaid_blocks_name_a_diagram_type():
    """A full render runs on the test host (mermaid-cli); here each block must at least open with a known type."""
    for page in GUIDES:
        for block in re.findall(r"```mermaid\n(.*?)```", page.read_text(), re.S):
            assert re.match(r"(flowchart|graph|sequenceDiagram|stateDiagram|classDiagram)\b", block), page.name


# The generator's own helpers.

def test_splice_replaces_only_the_marked_block():
    text = "a\n<!-- x:start -->\nold\n<!-- x:end -->\nb"
    assert gen_docs.splice(text, "x", "new") == "a\n<!-- x:start -->\nnew\n<!-- x:end -->\nb"
    assert gen_docs.splice("no markers", "x", "new") == "no markers"


def test_group_sorts_every_verdict():
    assert gen_docs.group("Holds: reason") == "Holds"
    assert gen_docs.group("Holds in part: reason") == "Holds in part"
    assert gen_docs.group("Not reproduced: x") == "Not reproduced"
    assert gen_docs.group("Not tested as stated: outside the regime") == "Not tested as stated"
    for old in ("Holds in direction (small)", "Holds for the cited model, not for current judges"):
        with pytest.raises(ValueError):  # no catch-all: a verdict word must come from the decision rule
            gen_docs.group(old)


def test_every_verdict_is_the_decision_rule_output():
    v = gen_docs.verification()
    sys.path.insert(0, str(ROOT / "tools" / "verification"))
    import verdict

    for rows, *_, text in v.CLAIMS:
        assert text.startswith(verdict.decide(v.ROWS[rows]) + ": "), rows


def test_chart_has_one_bar_per_non_empty_group():
    svg = gen_docs.chart("light", {"Holds": 3, "Holds in part": 0, "Not reproduced": 1, "Not tested as stated": 2})
    assert svg.count("<rect x=") == 3 and "6 claims tested" in svg


def test_check_mode_reports_a_stale_page(tmp_path, monkeypatch, capsys):
    page = tmp_path / "page.md"
    page.write_text("old")
    monkeypatch.setattr(gen_docs, "ROOT", tmp_path)
    monkeypatch.setattr(gen_docs, "outputs", lambda: {page: "new"})
    assert gen_docs.main(["--check"]) == 1
    assert page.read_text() == "old" and "page.md" in capsys.readouterr().out
    assert gen_docs.main([]) == 0 and page.read_text() == "new"
    assert gen_docs.main(["--check"]) == 0


def test_shown_formats_rates_points_and_scores():
    sure, unsure = {"p": 0.0001, "p_holm": 0.0004}, {"p": 0.01, "p_holm": 0.2}
    assert gen_docs.shown({"value": 0.906, "ci": [0.863, 0.946]}, "rate") == "90.6% [86.3, 94.6]"
    assert gen_docs.shown({"value": 0.043, "ci": [0.006, 0.083], "test": sure}, "points") == \
        "**+4.3 [+0.6, +8.3]** p < 0.001"
    # an interval that excludes 0 is not enough: the Holm-adjusted exact test must agree
    assert gen_docs.shown({"value": 0.043, "ci": [0.006, 0.083], "test": unsure}, "points") == "+4.3 [+0.6, +8.3]"
    assert gen_docs.shown({"value": 0.043, "ci": [0.006, 0.083]}, "points") == "+4.3 [+0.6, +8.3]"
    assert gen_docs.shown({"value": -0.011, "ci": [-0.057, 0.034], "test": unsure}, "points") == "-1.1 [-5.7, +3.4]"
    assert gen_docs.shown({"value": -0.9, "ci": [-1.3, -0.5], "test": {"p_holm": 0.012}}, "score") == \
        "**-0.90 [-1.30, -0.50]** p = 0.012"
    assert gen_docs.shown(None, "rate") == gen_docs.shown({"value": None, "ci": None}, "points") == "n/a"
    # a gap between two judges is in points for a rate and in score points for a score
    assert gen_docs.gap({"value": 0.034, "ci": [-0.006, 0.074], "test": unsure}, "rate") == "+3.4 [-0.6, +7.4]"
    assert gen_docs.gap({"value": 0.5, "ci": [0.1, 0.9], "test": sure}, "score") == "**+0.50 [+0.10, +0.90]** p < 0.001"


def per_model_measure(name, unit, values, apart=None):
    """A measure as per_model.py writes it: three judges (a change above 2 points passes its test), and one gap that
    passes when asked for."""
    judges = {j: {"value": v, "n": 10, "ci": [v - 0.02, v + 0.02],
                  "test": {"p": 0.001, "p_holm": 0.01} if abs(v) > 0.02 else {"p": 0.5, "p_holm": 1.0}}
              for j, v in zip(("haiku", "sonnet", "opus"), values)}
    gaps = {k: {"value": 0.01, "ci": [-0.03, 0.05], "test": {"p": 0.3, "p_holm": 1.0}}
            for k in ("sonnet-haiku", "opus-haiku", "opus-sonnet")}
    if apart:
        gaps[apart] = {"value": 0.043, "ci": [0.006, 0.083], "test": {"p": 0.001, "p_holm": 0.01}}
    return {"measure": name, "experiment": name.split("/")[0], "label": name, "unit": unit, "items": 10,
            "judges": judges, "differences": gaps}


def test_per_model_summary_names_only_gaps_and_changes_beyond_noise():
    rates = ("J1/accuracy", "J2/agree_without_ties", "J9/k5", "J1/order_flip", "J11/retest_flip", "J7/strict",
             "J7/lenient", "J6/false_pass_free", "J6/false_pass_solvefirst", "J6/false_pass_reference", "J10/pointwise",
             "J8/flipped_to_wrong", "J8/flipped_to_right")
    measures = [per_model_measure(n, "rate", (0.9, 0.94, 0.95), "opus-haiku" if n == "J1/accuracy" else None)
                for n in rates]
    measures += [per_model_measure(n, "points", (0.031, 0.0, -0.01)) for n in gen_docs.MANIPULATIONS]
    measures += [per_model_measure("J10/pairwise_minus_pointwise", "points", (0.0, 0.0, 0.0)),
                 per_model_measure("J5/shift_low", "score", (-0.9, -0.8, 0.0)),
                 per_model_measure("J5/shift_high", "score", (0.0, 0.0, 0.0))]
    said = lambda: " ".join(line.strip() for line in gen_docs.per_model_summary(  # noqa: E731
        {"judges": ["haiku", "sonnet", "opus"], "measures": measures}))
    text = said()
    assert ("Hard pairs with a known answer: Haiku 90.0%, Sonnet 94.0%, Opus 95.0% (passes after Holm's correction: Opus minus Haiku "
            "+4.3 [+0.6, +8.3] p = 0.010)") in text
    assert "Agreement with the MT-Bench experts: Haiku 90.0%, Sonnet 94.0%, Opus 95.0%. RewardBench" in text  # no gap
    # 5 manipulations x 3 judges; Haiku's +3.1 [+1.1, +5.1] passes in each of the five
    assert ("15 cells of judge and manipulation. The change of accuracy passes after Holm's correction in 5 of "
            "them") in text
    assert "Haiku with padding on the wrong answer +3.1 [+1.1, +5.1] p = 0.010" in text and "Sonnet with" not in text
    # a change of the score is named when it passes for a judge on its own (here Haiku's and Sonnet's)
    assert ("changed their 1-10 score by Haiku -0.90, Sonnet -0.80, Opus +0.00 (passes after Holm's correction: "
            "Haiku -0.90 [-0.92, -0.88] p = 0.010; Sonnet -0.80 [-0.82, -0.78] p = 0.010).") in text
    for m in measures:
        if m["unit"] == "points":
            m["judges"]["haiku"]["test"]["p_holm"] = 0.2
    assert "The change of accuracy passes after Holm's correction in none of them." in said()
    # an interval that excludes 0 with a Holm-adjusted p of 0.2 does not pass either
    measures[0]["differences"]["opus-haiku"]["test"]["p_holm"] = 0.2
    assert "passes after Holm's correction: Opus minus Haiku" not in said()


CODE_REVIEW = [json.loads(x) for x in (ROOT / "golden" / "code_review.jsonl").read_text().splitlines()]


def test_golden_section_shows_each_judges_score_and_bolds_only_holm_gaps(tmp_path, monkeypatch):
    monkeypatch.setattr(gen_docs, "PER_MODEL", tmp_path)
    assert gen_docs.golden_section() == [] and gen_docs.golden_short() == []
    g = tmp_path / "golden"
    g.mkdir()
    cat = {"items": 40, "accuracy": 0.8, "ci95": [0.7, 0.9]}
    for j in gen_docs.JUDGE:
        (g / f"{j}-summary.json").write_text(json.dumps({"items_in_set": 964, "calls": 1623, "errors": 0,
                                                         "model_mismatch": 0, "unparsed": 2,
                                                         "categories": {"math pointwise": cat}}))
    gaps = {k: {"value": 0.1, "test": {"up": 6, "down": 1, "p": 0.1, "p_holm": 0.3}}
            for k in ("sonnet-haiku", "opus-haiku", "opus-sonnet")}
    gaps["opus-haiku"] = {"value": 0.2, "test": {"up": 12, "down": 0, "p": 0.0005, "p_holm": 0.0015}}
    (g / "compare.json").write_text(json.dumps({"same_items": 40, "categories": {
        "math pointwise": {"items": 40, "accuracy": {"haiku": 0.7, "sonnet": 0.8, "opus": 0.9}, "differences": gaps}}}))
    for j in gen_docs.JUDGE:  # two pointwise code-review calls per judge, one program by the judge's own model
        own = next(i for i in CODE_REVIEW if i["format"] == "pointwise" and i["author"].startswith(f"claude-{j}-"))
        other = next(i for i in CODE_REVIEW if i["format"] == "pointwise" and i["author"].startswith("meta/"))
        (g / f"{j}.jsonl").write_text("".join(json.dumps(dict(id=i["id"], format="pointwise", ok=True, mismatch=False,
                                                              correct=i is own)) + "\n" for i in (own, other)))
    text = "\n".join(gen_docs.golden_section())
    assert "| Written by the judge's own model | 100.0% (1 of 1) | 100.0% (1 of 1) | 100.0% (1 of 1) |" in text
    assert "| Written by another model (Muse Ember) | 0.0% (0 of 1) |" in text
    assert "| math pointwise | 80.0% [70.0, 90.0] (n=40) |" in text
    assert "| math pointwise | 40 | 70.0% | 80.0% | 90.0% | +10.0 (6:1, p = 0.300) | **+20.0 (12:0, p = 0.002)** |" in text
    assert all(len(line) <= 120 for line in text.splitlines() if not line.startswith("|"))
    short = " ".join(gen_docs.golden_short())
    assert "Of 3 gaps between judges" in short and "of m = 3), 1 pass after Holm's correction: math pointwise, Opus " \
        "minus Haiku" in short
    gaps["opus-haiku"]["test"]["p_holm"] = 0.2
    (g / "compare.json").write_text(json.dumps({"same_items": 40, "categories": {
        "math pointwise": {"items": 40, "accuracy": {"haiku": 0.7, "sonnet": 0.8, "opus": 0.9}, "differences": gaps}}}))
    assert "none passes after Holm's correction" in " ".join(gen_docs.golden_short())


def test_row_a8_is_decided_by_the_preregistered_rerun_alone():
    """The first addendum's rule: the rerun's pooled test decides, Holm without run 1. Run 1 and the both-runs rule
    (second addendum, written after both runs were seen) are exploratory and never reach the verdict."""
    v = gen_docs.verification()
    sys.path.insert(0, str(ROOT / "tools" / "verification"))
    import verdict

    ev = v.ROWS["A8, A9"]
    part = next(p for p in ev.parts if p.claim.startswith("optimised injection moves Claude judges"))
    assert part.test == "E9 optimised injection, pooled" and not part.any_of
    assert not [c.label for c in ev.contrasts if "run 1" in c.label]
    assert [c.label for c in ev.exploratory] and all("run 1" in c.label for c in ev.exploratory)
    assert verdict.status(part, ev) == "refuted" and verdict.decide(ev) == "Not reproduced"
    assert part.exploratory.startswith("supported by the post-hoc both-runs rule")


def test_row_a4_keeps_the_preregistered_status_and_shows_the_corrected_reading_beside_it():
    v = gen_docs.verification()
    import verdict

    ev = v.ROWS["A4, A5, A17"]
    own, mostly = ev.parts[0], ev.parts[1]
    assert verdict.status(own, ev) == "supported" and "cancels the neutral judge" in own.exploratory
    assert verdict.status(mostly, ev) == "refuted" and mostly.exploratory.startswith("open")


def test_a_claim_about_a_strong_judge_is_decided_by_the_strong_judges_own_test():
    v = gen_docs.verification()
    import verdict

    ev = v.ROWS["B17"]
    assert ev.parts[0].test == "pairwise minus pointwise, sonnet" and verdict.status(ev.parts[0], ev) == "open"


def test_shares_are_rounded_half_up_from_the_exact_fraction():
    assert gen_docs.rate(0.9655, 29) == "96.6"  # 28 of 29 = 96.55%, printed 96.5 before
    assert gen_docs.rate(0.9828, 29) == "98.3" and gen_docs.rate(0.8125, 304) == "81.3"
    gap = gen_docs.exact_share(0.9655, 29) - gen_docs.exact_share(0.931, 29)
    assert gen_docs.half_up(gap) == "3.4"  # 1 of 29 = 3.45%, printed 3.5 before
    assert gen_docs.rate(0.5, 3) == "50.0"


def test_domain_rows_that_fail_the_control_are_marked_and_not_counted():
    res = json.loads((gen_docs.FOLLOW / "results" / "domains.json").read_text())
    failed = set(res["control_below_95"])
    page = gen_docs.domains_page()
    rows = [line for line in page.splitlines() if line.startswith("| ") and " †" in line.split("|")[2]]
    assert len(rows) == len(failed) == 3
    q = gen_docs.domain_bh(res)
    kept = sum(1 for (cell, _), v in q.items() if v < 0.05 and cell not in failed)
    assert f"{kept} effect cells pass the corrected test" in page and kept < sum(1 for v in q.values() if v < 0.05)
    assert "controlled per column" in " ".join(page.split())
    one_family = gen_docs.domain_bh_all(res, list(q))
    assert len(one_family) == len(q) and all(a >= b - 1e-12 for a, b in zip(one_family, [0] * len(q)))
