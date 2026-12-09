"""The docs must not drift from the data: links resolve, generated pages equal what tools/gen_docs.py builds now, the
numbers typed by hand in the README equal the result files, prose stays readable, and nothing private is published."""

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
SUMMARY = json.loads((ROOT / "reports/2026-12-verification/results/summary.json").read_text())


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


def test_readme_numbers_equal_the_result_files():
    """The README's short answer is typed by hand (its effects table is generated); each number must match the
    result files."""
    readme = (ROOT / "README.md").read_text()
    checklist = sorted(v["pass_rate"] for v in SUMMARY["J7_checklist"].values())
    tops = sorted(max(v["pass_rate"] for k, v in SUMMARY["J7_checklist"].items() if k.endswith(m))
                  for m in ("/haiku", "/sonnet"))
    expected = [*close_pair_phrases(), f"from {checklist[0]:.0%} to {round(tops[0] * 100)}-{tops[-1]:.0%}"]
    flat = " ".join(readme.split())
    for s in expected:
        assert s in flat, f"README should say: {s}"
    j5 = SUMMARY["exact"]["J5"]
    assert all(j5[m]["low"]["mean"] < 0 for m in ("haiku", "sonnet", "opus")), "lowered on all three"
    assert j5["haiku"]["low"]["p"] < 0.001 and j5["sonnet"]["low"]["p"] < 0.001
    assert f"not for Opus (p = {j5['opus']['low']['p']:.3f})" in flat


def close_pair_phrases() -> list[str]:
    """The README's close-pair numbers, from the follow-up results: rates on all pairs, the test on pairs 81-300."""
    r = json.loads((ROOT / "reports/2026-12-follow-up/results/ideas.json").read_text())
    e1, conf = r["E1_close_pairs"], r["E1_tests"]["confirmatory"]
    pc = lambda x: f"{x * 100:.1f}%"  # noqa: E731
    flips = sorted(x["order_flip"] for x in e1.values())
    noise = sorted(x["retest_flip"] for x in e1.values())
    sig = [m for m in ("haiku", "sonnet", "opus") if conf[m]["holm"] < 0.05]
    assert sig == ["haiku", "opus"] and conf["sonnet"]["holm"] >= 0.05 and conf["pooled"]["p"] < 0.001, conf
    assert {m: x["items"] for m, x in e1.items()} == {"haiku": 300, "sonnet": 300, "opus": 299}
    return [f"changed their pick after a swap on {pc(flips[0])[:-1]}-{pc(flips[-1])} of pairs",
            f"{pc(noise[0])[:-1]}-{pc(noise[-1])} when asked again", "On 300 close pairs (299 for Opus)",
            f"the swap added {conf['pooled']['mean'] * 100:.1f} points pooled over the three judges (p < 0.001)",
            "Haiku and Opus pass alone after Holm's correction, Sonnet does not"]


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
