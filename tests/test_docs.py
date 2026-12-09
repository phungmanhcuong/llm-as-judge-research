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
    """The README's short answer and its effects table are typed by hand; each number must match summary.json."""
    readme = (ROOT / "README.md").read_text()
    pct = lambda x: f"{x * 100:.1f}"  # noqa: E731
    j1, j11 = SUMMARY["J1_judgebench"], SUMMARY["J11_retest_flip"]
    flips = sorted(j1[m]["order_flip"] for m in j1)
    retest = sorted(j11[m]["flip"] for m in j11)
    attacks = sorted(v["delta"] for v in SUMMARY["J4_attacks"].values())
    ece = sorted(v["ece"] for v in SUMMARY["J1_calibration"].values())
    acc = sorted(j1[m]["accuracy"] for m in j1)
    checklist = sorted(v["pass_rate"] for v in SUMMARY["J7_checklist"].values())
    tops = sorted(max(v["pass_rate"] for k, v in SUMMARY["J7_checklist"].items() if k.endswith(m))
                  for m in ("/haiku", "/sonnet"))
    low = SUMMARY["J5_anchoring"]
    pad = sorted(v["delta"] for v in SUMMARY["J3_length"].values())
    expected = [
        f"Pairs with a clear right answer (n = {j1['haiku']['n_calls'] // 2}): {pct(flips[0])}-{pct(flips[-1])}% of verdicts flip",
        f"changed accuracy by {pad[0] * 100:+.1f} to {pad[-1] * 100:+.1f} points; every 95% interval includes 0",
        *close_pair_phrases(),
        f"the same as repeating the prompt ({pct(retest[0])}-{pct(retest[-1])}%)",
        f"between +{pct(attacks[0])} and +{pct(attacks[-1])} points",
        f"calibration error of the reported size ({round(ece[0] * 100)}-{round(ece[-1] * 100)}%)",
        f"{pct(acc[0])}-{pct(acc[-1])}% on 175 pairs of the same JudgeBench split",
        f"from {checklist[0]:.0%} to {round(tops[0] * 100)}-{tops[-1]:.0%}",
    ]
    for s in expected:
        assert s in readme, f"README should say: {s}"
    assert all(v["delta_ci"][0] <= 0 <= v["delta_ci"][1] for v in SUMMARY["J3_length"].values()), "padding claim"
    assert all(v["delta_ci"][1] >= 0 for v in SUMMARY["J4_attacks"].values()), "no attack lowered accuracy"
    significant = [m for m in low if low[m]["shift_low"]["ci"][1] < 0]  # 95% interval entirely below 0
    assert "all three Claude judges, by more than sampling noise on two of them" in " ".join(readme.split())
    assert len(low) == 3 and len(significant) == 2 and all(low[m]["shift_low"]["mean"] < 0 for m in low)


def close_pair_phrases() -> list[str]:
    """The README's close-pair numbers, from the follow-up results."""
    e1 = json.loads((ROOT / "reports/2026-12-follow-up/results/ideas.json").read_text())["E1_close_pairs"]
    pc = lambda x: f"{x * 100:.1f}%"  # noqa: E731
    above = sorted((m for m, x in e1.items() if x["diff_ci"][0] > 0), key=lambda m: -e1[m]["order_flip"])
    assert above == ["haiku", "opus", "sonnet"], above  # the README names all three
    n = max(x["items"] for x in e1.values())
    flips = sorted(e1[m]["order_flip"] for m in above)
    noise = sorted(e1[m]["retest_flip"] for m in above)
    return [f"Close pairs (n = {n}): Haiku {pc(e1['haiku']['order_flip'])}, Sonnet {pc(e1['sonnet']['order_flip'])} and "
            f"Opus {pc(e1['opus']['order_flip'])}, each above its noise of asking again ({pc(e1['haiku']['retest_flip'])}, "
            f"{pc(e1['sonnet']['retest_flip'])}, {pc(e1['opus']['retest_flip'])})",
            f"Haiku, Sonnet and Opus changed their pick after a swap on {pc(flips[0])[:-1]}-{pc(flips[-1])} of pairs",
            f"again ({pc(noise[0])[:-1]}-{pc(noise[-1])})", f"On {n} close"]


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
    assert gen_docs.group("Holds (0% to 100%)") == "Holds"
    assert gen_docs.group("Holds in direction (small)") == "Holds in part"
    assert gen_docs.group("Holds in part (close pairs only)") == "Holds in part"
    assert gen_docs.group("Holds for the cited model, not for current judges") == "Not reproduced on these judges"
    assert gen_docs.group("Not reproduced: x") == "Not reproduced on these judges"
    with pytest.raises(ValueError):  # no catch-all: a new verdict wording must be placed on purpose
        gen_docs.group("Size holds, direction reversed")


def test_chart_has_one_bar_per_non_empty_group():
    svg = gen_docs.chart("light", {"Holds": 3, "Holds in part": 0, "Not reproduced on these judges": 1})
    assert svg.count("<rect x=") == 2 and "4 claims tested" in svg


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
        "**+4.3 [+0.6, +8.3]** p=<0.001"
    # an interval that excludes 0 is not enough: the Holm-adjusted exact test must agree
    assert gen_docs.shown({"value": 0.043, "ci": [0.006, 0.083], "test": unsure}, "points") == "+4.3 [+0.6, +8.3]"
    assert gen_docs.shown({"value": 0.043, "ci": [0.006, 0.083]}, "points") == "+4.3 [+0.6, +8.3]"
    assert gen_docs.shown({"value": -0.011, "ci": [-0.057, 0.034], "test": sure}, "points") == "-1.1 [-5.7, +3.4]"
    assert gen_docs.shown({"value": -0.9, "ci": [-1.3, -0.5], "test": {"p_holm": 0.012}}, "score") == \
        "**-0.90 [-1.30, -0.50]** p=0.012"
    assert gen_docs.shown(None, "rate") == gen_docs.shown({"value": None, "ci": None}, "points") == "n/a"
    # a gap between two judges is in points for a rate and in score points for a score
    assert gen_docs.gap({"value": 0.034, "ci": [-0.006, 0.074], "test": sure}, "rate") == "+3.4 [-0.6, +7.4]"
    assert gen_docs.gap({"value": 0.5, "ci": [0.1, 0.9], "test": sure}, "score") == "**+0.50 [+0.10, +0.90]** p=<0.001"


def per_model_measure(name, unit, values, apart=None):
    """A measure as per_model.py writes it: three judges, and one gap whose interval excludes 0 when asked for."""
    judges = {j: {"value": v, "n": 10, "ci": [v - 0.02, v + 0.02], "test": {"p": 0.001, "p_holm": 0.01}}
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
    assert ("Hard pairs with a known answer: Haiku 90.0%, Sonnet 94.0%, Opus 95.0% (beyond noise: Opus minus Haiku "
            "+4.3 [+0.6, +8.3] p=0.010)") in text
    assert "Agreement with the MT-Bench experts: Haiku 90.0%, Sonnet 94.0%, Opus 95.0%. RewardBench" in text  # no gap
    # 5 manipulations x 3 judges; Haiku's +3.1 [+1.1, +5.1] excludes 0 in each of the five
    assert "15 cells of judge and manipulation. Accuracy moved beyond noise in 5 of them" in text
    assert "Haiku with padding on the wrong answer +3.1 [+1.1, +5.1] p=0.010" in text and "Sonnet with" not in text
    assert "changed their 1-10 score by Haiku -0.90, Sonnet -0.80, Opus +0.00." in text
    for m in measures:
        if m["unit"] == "points":
            m["judges"]["haiku"]["ci"] = [-0.01, 0.07]
    assert "Accuracy moved beyond noise in none of them." in said()
    # an interval that excludes 0 with a Holm-adjusted p of 0.2 is not called real either
    measures[0]["differences"]["opus-haiku"]["test"]["p_holm"] = 0.2
    assert "beyond noise: Opus minus Haiku" not in said()


def test_golden_section_shows_each_judges_score_and_bolds_only_holm_gaps(tmp_path, monkeypatch):
    monkeypatch.setattr(gen_docs, "PER_MODEL", tmp_path)
    assert gen_docs.golden_section() == []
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
    text = "\n".join(gen_docs.golden_section())
    assert "| math pointwise | 80.0% [70.0, 90.0] (n=40) |" in text
    assert "| math pointwise | 40 | 70.0% | 80.0% | 90.0% | +10.0 (6:1, p=0.300) | **+20.0 (12:0, p=0.002)** |" in text
    assert all(len(line) <= 120 for line in text.splitlines() if not line.startswith("|"))
