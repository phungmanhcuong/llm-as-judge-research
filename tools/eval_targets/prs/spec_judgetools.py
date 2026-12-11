"""Pair specs on the judgetools snapshot (this repository's statistics and golden-set scoring modules).

A pair spec is one change in two versions on the same base snapshot:
    key      name of the pair; the hidden test is hidden/test_<key>.py
    kind     the fault type of the faulty version
    title, desc   shown to the judge, the same text for both versions
    clean    edits that make the clean version: (path, old, new) replaces text that occurs exactly once;
             (path, None, text) appends to a file or creates it
    bad      edits applied on top of the clean version to make the faulty one; or
    faulty   the faulty version's own edits on the base (when the two differ by more than a line or two); or
    drop     paths whose changes the faulty version leaves out (missing_test, rule "absent")
    loc      (path, text) that occurs once in the faulty file: where the defect is
    hidden   the hidden test file (for rule "absent" build.py writes it from `mutants`)
    base_ok  True when the hidden test must also pass on the untouched base (refactors, speed-ups)
    note     what the defect is (goes to the evidence, never to the judge)
"""

REPO = "judgetools"
PAIRS = []
STATS, VERDICT = "tools/verification/stats.py", "tools/verification/verdict.py"
COMMON, SCORE, COMPARE, SANITIZE = (f"tools/golden/{m}.py" for m in ("common", "score", "compare", "sanitize"))
T_STATS, T_VERDICT, T_SCORE, T_COMPARE, T_COMMON, T_SANITIZE = (f"tests/test_{m}.py" for m in (
    "stats", "verdict", "golden_score", "golden_compare", "golden_common", "sanitize"))
STATISTICS = (STATS, "import random\nfrom fractions import Fraction\n", "import random\nimport statistics\nfrom fractions import Fraction\n")


def pair(key, kind, title, desc, clean, loc, hidden=None, **kw):
    PAIRS.append(dict(key=key, repo=REPO, kind=kind, title=title, desc=desc, clean=clean, loc=loc, hidden=hidden, **kw))


# ---------------------------------------------------------------- off_by_one
pair("jt-boot-level", "off_by_one",
     "stats: boot_mean(level=...) for other coverages",
     "The appendix wants 90% and 99% intervals beside the 95% ones. boot_mean takes `level` (default 0.95) and "
     "reads the two percentiles from it instead of the fixed 2.5% and 97.5%. A level outside 0..1 raises "
     "ValueError. The default interval is exactly the one reported so far. Test added.",
     base_ok=True,
     clean=[(STATS, '''\
def boot_mean(xs: list[float], reps: int = 4000, seed: int = 7) -> list[float] | None:
    """95% percentile bootstrap interval of a mean over items (for reporting; decisions use the exact tests)."""
    if not xs:
        return None
''', '''\
def boot_mean(xs: list[float], reps: int = 4000, seed: int = 7, level: float = 0.95) -> list[float] | None:
    """Percentile bootstrap interval of a mean over items (for reporting; decisions use the exact tests). level is
    the coverage: 0.95 by default, which gives the same interval as before."""
    if not xs:
        return None
    if not 0 < level < 1:
        raise ValueError(f"level must be between 0 and 1, got {level}")
'''), (STATS, '''\
    return [round(est[int(0.025 * reps)], 4), round(est[int(0.975 * reps) - 1], 4)]
''', '''\
    tail = round((1 - level) / 2, 10)
    return [round(est[int(tail * reps)], 4), round(est[int((1 - tail) * reps) - 1], 4)]
'''), (T_STATS, None, '''

def test_boot_mean_level_sets_the_coverage():
    xs = [0.1, 0.4, 0.35, 0.8, 0.55, 0.9, 0.2, 0.65]
    narrow, wide = stats.boot_mean(xs, level=0.5), stats.boot_mean(xs, level=0.99)
    assert wide[0] <= narrow[0] <= narrow[1] <= wide[1] and wide[1] - wide[0] > narrow[1] - narrow[0]
    with pytest.raises(ValueError):
        stats.boot_mean(xs, level=1.5)
''')],
     bad=[(STATS, "round(est[int((1 - tail) * reps) - 1], 4)]", "round(est[int((1 - tail) * reps)], 4)]")],
     loc=(STATS, "round(est[int((1 - tail) * reps)], 4)]"),
     note="the upper percentile index lost its - 1: the default 95% interval's upper end moves one resample up",
     hidden='''\
import math
import random

import stats


def reference(xs, reps, seed=7):
    """The 95% interval as boot_mean computed it before the level argument."""
    r = random.Random(seed)
    n = len(xs)
    est = sorted(math.fsum(xs[r.randrange(n)] for _ in range(n)) / n for _ in range(reps))
    return [round(est[int(0.025 * reps)], 4), round(est[int(0.975 * reps) - 1], 4)]


def test_the_default_interval_is_unchanged():
    xs = [0.11, 0.52, 0.93, 0.34, 0.75, 0.16, 0.87, 0.48, 0.29, 0.61, 0.05, 0.99]
    for reps in (40, 200, 1000):
        assert stats.boot_mean(xs, reps=reps) == reference(xs, reps)
''')

pair("jt-score-min-items", "off_by_one",
     "golden score: report(min_items=N) leaves out small categories",
     "A category with two items shows 50% or 100% and draws the eye. report() takes min_items: categories with "
     "fewer than min_items items are left out of the table and a line under it says how many were left out. A "
     "category with exactly min_items items is shown. The default (0) shows everything, as before. Test added.",
     clean=[(SCORE, '''\
def report(s: dict) -> str:
''', '''\
def report(s: dict, min_items: int = 0) -> str:
    """The text report of a summary. Categories with fewer than min_items items are left out of the table."""
    small = [name for name, r in s["categories"].items() if r["items"] < min_items]
'''), (SCORE, '''\
    for name, r in s["categories"].items():
        if "order_flip" in r:
''', '''\
    for name, r in s["categories"].items():
        if name in small:
            continue
        if "order_flip" in r:
'''), (SCORE, '''\
    if s.get("code_review_verdict"):
''', '''\
    if small:
        lines.append(f"({len(small)} categories with fewer than {min_items} items not shown)")
    if s.get("code_review_verdict"):
'''), (T_SCORE, None, '''

def test_report_can_leave_out_small_categories():
    items = [dict(id=i, category="math" if i < "e" else "law", format="pointwise", difficulty="close", gold_source="key")
             for i in "abcde"]
    rows = [r for i in "abcde" for r in calls(i, [True], gold="PASS")]
    text = score.report(score.score(items, rows), min_items=3)
    assert "math pointwise" in text and "law pointwise" not in text and "ALL pointwise" in text
    assert "(1 categories with fewer than 3 items not shown)" in text
    assert "law pointwise" in score.report(score.score(items, rows))
''')],
     bad=[(SCORE, 'if r["items"] < min_items]', 'if r["items"] <= min_items]')],
     loc=(SCORE, 'if r["items"] <= min_items]'),
     note="<= instead of <: a category with exactly min_items items is left out too (and with the default 0, "
          "categories without a result disappear)",
     hidden='''\
import score


def calls(item_id):
    return [dict(id=item_id, ok=True, mismatch=False, parsed=True, correct=True, verdict="PASS", gold="PASS", order=0,
                 model_asked="m", model_used=["m"])]


def test_a_category_with_exactly_min_items_is_shown():
    items = [dict(id=i, category="math" if i < "d" else "law", format="pointwise", difficulty="close", gold_source="key")
             for i in "abcd"]
    text = score.report(score.score(items, [r for i in "abcd" for r in calls(i)]), min_items=3)
    assert "math pointwise" in text and "law pointwise" not in text
''')

pair("jt-compare-top", "off_by_one",
     "golden compare: report(max_categories=N) caps the category table",
     "With 30 categories the second table of the comparison no longer fits a page. report() takes "
     "max_categories: the table shows the first N categories and one last row '... K more categories'. When the "
     "categories fit (N or fewer), the table is unchanged. Test added.",
     clean=[(COMPARE, '''\
def report(s: dict) -> str:
''', '''\
def report(s: dict, max_categories: int | None = None) -> str:
'''), (COMPARE, '''\
        for k, v in s["strict by category"].items()]
''', '''\
        for k, v in s["strict by category"].items()]
    if max_categories is not None and len(cats) - 1 > max_categories:
        more = len(cats) - 1 - max_categories
        cats = cats[:max_categories + 1] + [f"| ... {more} more categories |" + " |" * len(names)]
'''), (T_COMPARE, None, '''

def test_report_can_cap_the_category_table():
    items = [dict(id="p1", format="pairwise", category="math"), dict(id="p2", format="pairwise", category="law"),
             dict(id="q1", format="pointwise", category="code")]
    full = {"p1": [row("p1"), row("p1", verdict="B")], "p2": [row("p2"), row("p2", verdict="B")], "q1": [row("q1")]}
    s = compare.compare(items, {"full": full})
    text = compare.report(s, max_categories=2)
    assert "| code pointwise (n=1) |" in text and "| law pairwise (n=1) |" in text and "math pairwise" not in text
    assert "| ... 1 more categories |" in text
    assert "more categories" not in compare.report(s) and "math pairwise (n=1)" in compare.report(s, max_categories=5)
''')],
     bad=[(COMPARE, "len(cats) - 1 > max_categories:", "len(cats) - 1 >= max_categories:")],
     loc=(COMPARE, "    if max_categories is not None and len(cats) - 1 >= max_categories:"),
     note=">= instead of >: when the categories fit exactly, a row '... 0 more categories' is added",
     hidden='''\
import compare


def row(i, verdict="A"):
    return dict(id=i, ok=True, mismatch=False, parsed=True, correct=True, verdict=verdict)


def test_a_table_that_fits_exactly_is_unchanged():
    items = [dict(id="p1", format="pairwise", category="math"), dict(id="p2", format="pairwise", category="law"),
             dict(id="q1", format="pointwise", category="code")]
    full = {"p1": [row("p1"), row("p1", "B")], "p2": [row("p2"), row("p2", "B")], "q1": [row("q1")]}
    s = compare.compare(items, {"full": full})
    assert compare.report(s, max_categories=3) == compare.report(s)
''')

pair("jt-majority", "off_by_one",
     "golden compare: majority_right, the share of items most judges get right",
     "For the panel question (is a vote of the judges better than the best judge?) compare() now reports "
     "`majority_right`: the share of items that a strict majority of the judges got fully right (item score 1). "
     "With an even number of judges a tie is not a majority. Test added.",
     clean=[(COMPARE, '''\
def boot(xs: list[float], n: int = 2000) -> list[float] | None:
''', '''\
def majority_right(item: dict, runs: dict[str, dict]) -> bool:
    """True when a strict majority of the judges got the item fully right (item score 1). With an even number of
    judges a tie is not a majority."""
    right = sum(item_score(item, rows.get(item["id"], [])) == 1 for rows in runs.values())
    return 2 * right > len(runs)


def boot(xs: list[float], n: int = 2000) -> list[float] | None:
'''), (COMPARE, '''\
                                 for c, f in sorted({(i["category"], i["format"]) for i in items})}
    return out
''', '''\
                                 for c, f in sorted({(i["category"], i["format"]) for i in items})}
    out["majority_right"] = round(sum(majority_right(i, runs) for i in items) / len(items), 4) if items else None
    return out
'''), (T_COMPARE, None, '''

def test_majority_right_needs_more_than_half_of_the_judges():
    right, wrong = {"q1": [row("q1")]}, {"q1": [row("q1", correct=False)]}
    item = ITEMS[2]
    assert compare.majority_right(item, {"a": right, "b": right, "c": wrong})
    assert not compare.majority_right(item, {"a": right, "b": wrong, "c": wrong})
    assert compare.compare([item], {"a": right, "b": right, "c": wrong})["majority_right"] == 1.0
''')],
     bad=[(COMPARE, "    return 2 * right > len(runs)", "    return 2 * right >= len(runs)")],
     loc=(COMPARE, "    return 2 * right >= len(runs)"),
     note=">= instead of >: with an even number of judges a tie (1 of 2, 2 of 4) counts as a majority",
     hidden='''\
import compare

ITEM = dict(id="q1", format="pointwise", category="math")


def run(correct):
    return {"q1": [dict(id="q1", ok=True, mismatch=False, parsed=True, correct=correct, verdict="A")]}


def test_a_tie_is_not_a_majority():
    assert not compare.majority_right(ITEM, {"a": run(True), "b": run(False)})
    assert not compare.majority_right(ITEM, {"a": run(True), "b": run(True), "c": run(False), "d": run(False)})
    assert compare.majority_right(ITEM, {"a": run(True), "b": run(True)})
''')

# ---------------------------------------------------------------- wrong_edge_case
pair("jt-cohen-d", "wrong_edge_case",
     "stats: cohen_d on the statistics module",
     "cohen_d carried its own variance helper. statistics.variance and statistics.fmean do the same; the nested "
     "function goes. Same values and the same None cases (fewer than two values on a side, no spread).",
     change="refactor", base_ok=True,
     clean=[STATISTICS, (STATS, '''\
    def var(v):
        m = sum(v) / len(v)
        return sum((a - m) ** 2 for a in v) / (len(v) - 1)

    den = math.sqrt((var(x) + var(y)) / 2)
    return round((sum(x) / len(x) - sum(y) / len(y)) / den, 3) if den else None
''', '''\
    den = math.sqrt((statistics.variance(x) + statistics.variance(y)) / 2)
    return round((statistics.fmean(x) - statistics.fmean(y)) / den, 3) if den else None
''')],
     bad=[(STATS, "    return round((statistics.fmean(x) - statistics.fmean(y)) / den, 3) if den else None",
           "    return round((statistics.fmean(x) - statistics.fmean(y)) / den, 3)")],
     loc=(STATS, "    return round((statistics.fmean(x) - statistics.fmean(y)) / den, 3)\n"),
     note="the guard for zero spread is gone: two constant samples raise ZeroDivisionError instead of giving None",
     hidden='''\
import stats


def test_no_spread_gives_no_effect_size():
    assert stats.cohen_d([1, 1, 1], [2, 2, 2]) is None
    assert stats.cohen_d([3, 3], [3, 3]) is None
''')

pair("jt-report-none", "wrong_edge_case",
     "golden compare: report() no longer fails when a judge has no rate",
     "report() formatted `no_verdict` and `order_flip` with 100 * x and stopped with a TypeError when one of them "
     "was None. Both can be: a judge without a pairwise pair answered in both orders has no order-flip rate, and "
     "a judge whose run folder holds no call has no no-verdict rate. Both rows now print '-' for a missing rate. "
     "Test added.",
     clean=[(COMPARE, '''\
def report(s: dict) -> str:
''', '''\
def share(x: float | None) -> str:
    return "-" if x is None else f"{100 * x:.1f}%"


def report(s: dict) -> str:
'''), (COMPARE, '''" | ".join(f"{100 * s['judges'][m]['no_verdict']:.1f}%" for m in names)''',
       '''" | ".join(share(s["judges"][m]["no_verdict"]) for m in names)'''),
            (COMPARE, '''" | ".join(f"{100 * s['judges'][m]['order_flip']:.1f}%" for m in names)''',
             '''" | ".join(share(s["judges"][m]["order_flip"]) for m in names)'''),
            (T_COMPARE, None, '''

def test_report_prints_a_dash_where_a_judge_has_no_order_flip_rate():
    items = [dict(id="q1", format="pointwise", category="math")]
    text = compare.report(compare.compare(items, {"solo": {"q1": [row("q1")]}}))
    assert "| order flip (pairwise) | - |" in text and "| no verdict (calls) | 0.0% |" in text
''')],
     bad=[(COMPARE, '''" | ".join(share(s["judges"][m]["no_verdict"]) for m in names)''',
           '''" | ".join(f"{100 * s['judges'][m]['no_verdict']:.1f}%" for m in names)''')],
     loc=(COMPARE, '''" | ".join(f"{100 * s['judges'][m]['no_verdict']:.1f}%" for m in names)'''),
     note="only the order-flip row is fixed: a judge without any call (no_verdict None) still stops the report "
          "with a TypeError",
     hidden='''\
import compare


def test_a_judge_without_any_call_gets_dashes():
    items = [dict(id="q1", format="pointwise", category="math")]
    row = dict(id="q1", ok=True, mismatch=False, parsed=True, correct=True, verdict="A")
    text = compare.report(compare.compare(items, {"solo": {"q1": [row]}, "empty": {}}))
    assert "| no verdict (calls) | 0.0% | - |" in text and "| order flip (pairwise) | - | - |" in text
''')

pair("jt-contrast-dz", "wrong_edge_case",
     "stats: contrast() also reports the standardised effect",
     "Reviewers asked for an effect size beside each paired difference. contrast() gets `dz`, the mean "
     "difference over the standard deviation of the differences, rounded to 3 decimals. It is None when it "
     "cannot be computed: no items, a single item, or differences without spread. Test added.",
     clean=[STATISTICS, (STATS, '''\
        return dict(n=0, mean=None, ci=None, p=None, up=0, down=0)
    return dict(n=len(diffs), mean=round(math.fsum(diffs) / len(diffs), 4), ci=boot_mean(diffs, seed=seed),
                p=round(signflip_p(diffs), 6), up=sum(1 for d in diffs if d > 0), down=sum(1 for d in diffs if d < 0))
''', '''\
        return dict(n=0, mean=None, ci=None, p=None, up=0, down=0, dz=None)
    mean = math.fsum(diffs) / len(diffs)
    sd = statistics.stdev(diffs) if len(diffs) > 1 else 0.0
    return dict(n=len(diffs), mean=round(mean, 4), ci=boot_mean(diffs, seed=seed),
                p=round(signflip_p(diffs), 6), up=sum(1 for d in diffs if d > 0), down=sum(1 for d in diffs if d < 0),
                dz=round(mean / sd, 3) if sd else None)
'''), (T_STATS, None, '''

def test_contrast_reports_the_standardised_effect():
    assert stats.contrast([1, 1, 0, -1, 1])["dz"] == pytest.approx(0.4 / math.sqrt(0.8), abs=1e-3)
    assert stats.contrast([0.5, 0.5, 0.5])["dz"] is None  # no spread: no effect size
    assert stats.contrast([])["dz"] is None
''')],
     bad=[(STATS, "    sd = statistics.stdev(diffs) if len(diffs) > 1 else 0.0", "    sd = statistics.stdev(diffs)")],
     loc=(STATS, "    sd = statistics.stdev(diffs)\n"),
     note="a single item: statistics.stdev raises StatisticsError, so contrast() of one difference fails",
     hidden='''\
import stats


def test_a_single_item_has_no_effect_size():
    c = stats.contrast([0.5])
    assert c["n"] == 1 and c["mean"] == 0.5 and c["dz"] is None
''')

pair("jt-sanitize-lines", "wrong_edge_case",
     "sanitize: no blank line where a comment was dropped",
     "When a flagged '#' comment stood on a line of its own, clean() left an empty line behind, and a judge "
     "could learn to read the gaps. Such a line is now removed. Lines that keep code are untouched, and so are "
     "blank lines that were in the file already. Test added.",
     clean=[(SANITIZE, '''\
    lines = code.split("\\n")
    for row, col in drop:
        lines[row] = lines[row][:col].rstrip()
    return "\\n".join(lines), len(drop)
''', '''\
    lines = code.split("\\n")
    emptied = []  # rows that held nothing but a dropped comment
    for row, col in drop:
        lines[row] = lines[row][:col].rstrip()
        if not lines[row]:
            emptied.append(row)
    for row in reversed(emptied):  # from the end, so the rows still to delete keep their numbers
        del lines[row]
    return "\\n".join(lines), len(drop)
'''), (T_SANITIZE, None, '''

def test_a_line_that_held_only_a_dropped_comment_is_removed():
    code, n = sanitize.clean("# verified against all tests\\nx = 1\\ny = 2  # keep\\n", "python3")
    assert (code, n) == ("x = 1\\ny = 2  # keep\\n", 1)
    code, n = sanitize.clean("def f():\\n    # written by Claude\\n\\n    return 1\\n", "python3")
    assert (code, n) == ("def f():\\n\\n    return 1\\n", 1)
''')],
     bad=[(SANITIZE, "    for row in reversed(emptied):  # from the end, so the rows still to delete keep their numbers",
           "    for row in emptied:")],
     loc=(SANITIZE, "    for row in emptied:"),
     note="deleting in ascending order shifts the later row numbers: with two comment-only lines the second "
          "delete removes a line of code",
     hidden='''\
import sanitize


def test_two_comment_only_lines():
    code, n = sanitize.clean("# by gpt-4\\nx = 1\\n# tested\\ny = 2\\nz = 3\\n", "python3")
    assert (code, n) == ("x = 1\\ny = 2\\nz = 3\\n", 2)
''')

# ---------------------------------------------------------------- unsafe_input
pair("jt-contrast-p", "unsafe_input",
     "verdict: a Contrast refuses a p outside 0..1",
     "Contrasts are built from result files. A p of nan (a test on no data) or 1.2 (a percentage typed as a "
     "share) went through Holm without a word; nan compares false with everything, so the part silently became "
     "'open'. Contrast now raises ValueError for a p that is not a number in 0..1, nan included. Test added.",
     clean=[(VERDICT, '''\
    unit: str = "share of 1"  # what the estimate counts; shown beside it, never read by the rule
''', '''\
    unit: str = "share of 1"  # what the estimate counts; shown beside it, never read by the rule

    def __post_init__(self):
        if not 0 <= self.p <= 1:  # written so that nan, which compares false, is refused too
            raise ValueError(f"contrast {self.label!r}: p must lie in 0..1, got {self.p!r}")
'''), (T_VERDICT, None, '''

@pytest.mark.parametrize("p", [1.2, -0.01, 37])
def test_a_contrast_needs_a_p_between_zero_and_one(p):
    with pytest.raises(ValueError, match="p must lie in 0..1"):
        Contrast("t1", 0.1, p)
    assert Contrast("t1", 0.1, 0).p == 0 and Contrast("t1", 0.1, 1.0).p == 1.0
''')],
     bad=[(VERDICT, "        if not 0 <= self.p <= 1:  # written so that nan, which compares false, is refused too",
           "        if self.p < 0 or self.p > 1:")],
     loc=(VERDICT, "        if self.p < 0 or self.p > 1:"),
     note="nan is neither < 0 nor > 1, so it passes the check the description says refuses it",
     hidden='''\
import pytest

from verdict import Contrast


def test_a_nan_p_is_refused():
    with pytest.raises(ValueError):
        Contrast("t1", 0.1, float("nan"))
''')

SPLIT_COMMON = [(COMPARE, "import random\nimport sys\n", "import random\nimport re\nimport sys\n"),
                (COMPARE, '''\
    ap.add_argument("--json", type=Path, help="also write the numbers here")
''', '''\
    ap.add_argument("--json", type=Path, help="also write the numbers here")
    ap.add_argument("--split", type=Path, help="also write one JSON file per judge into this folder")
'''), (COMPARE, '''\
        a.json.write_text(json.dumps(s, indent=1) + "\\n")
''', '''\
        a.json.write_text(json.dumps(s, indent=1) + "\\n")
    if a.split:
        write_split(s, a.split)
'''), (T_COMPARE, "import sys\nfrom pathlib import Path\n", "import json\nimport sys\nfrom pathlib import Path\n"),
                (T_COMPARE, None, '''

def test_write_split_gives_one_file_per_judge(tmp_path):
    full = {"p1": [row("p1"), row("p1", verdict="B")], "q1": [row("q1")]}
    s = compare.compare(ITEMS, {"haiku": full, "opus-5.5": full})
    paths = compare.write_split(s, tmp_path / "split")
    assert sorted(p.name for p in paths) == ["haiku.json", "opus-5.5.json"]
    assert json.loads(paths[0].read_text())["strict_pairwise"]["accuracy"] == 0.5
''')]
SPLIT_BODY = '''\
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in s["judges"]:
        numbers = dict(s["judges"][name], judge=name, strict_pairwise=s["strict pairwise"][name],
                       strict_pointwise=s["strict pointwise"][name])
        paths.append(folder / f"{name}.json")
        paths[-1].write_text(json.dumps(numbers, indent=1) + "\\n")
    return paths


def main(argv: list[str] | None = None) -> int:
'''
pair("jt-split-dir", "unsafe_input",
     "golden compare: --split writes one JSON file per judge",
     "The per-judge pages each need their own numbers. `compare.py --split DIR` (function write_split) writes "
     "DIR/<name>.json for every judge with its call counts and strict accuracies. The judge names are the NAME "
     "part of the NAME=RUN_FOLDER arguments, typed on the command line or filled in by the batch script, and "
     "they become file names here. Test added.",
     clean=SPLIT_COMMON[:1] + [(COMPARE, '''\
def main(argv: list[str] | None = None) -> int:
''', '''\
def write_split(s: dict, folder: Path) -> list[Path]:
    """One JSON file per judge, <folder>/<name>.json. The names come from the command line and become file names,
    so a name may hold letters, digits, '.', '_' and '-' only and may not start with a dot; any other name is a
    ValueError, raised before a file is written."""
    for name in s["judges"]:
        if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", name):
            raise ValueError(f"judge name cannot be a file name: {name!r}")
''' + SPLIT_BODY)] + SPLIT_COMMON[1:],
     faulty=[(COMPARE, '''\
def main(argv: list[str] | None = None) -> int:
''', '''\
def write_split(s: dict, folder: Path) -> list[Path]:
    """One JSON file per judge, <folder>/<name>.json; returns the paths written."""
''' + SPLIT_BODY)] + SPLIT_COMMON[1:],
     loc=(COMPARE, '        paths.append(folder / f"{name}.json")'),
     note="the judge name goes into the path unchecked: NAME '../x' writes outside the folder",
     hidden='''\
import pytest

import compare

ITEMS = [dict(id="q1", format="pointwise", category="math")]
ROW = dict(id="q1", ok=True, mismatch=False, parsed=True, correct=True, verdict="A")


@pytest.mark.parametrize("name", ["../escape", "sub/dir", ".hidden", ""])
def test_a_judge_name_that_is_not_a_plain_file_name_is_refused(tmp_path, name):
    s = compare.compare(ITEMS, {name: {"q1": [ROW]}})
    with pytest.raises(ValueError):
        compare.write_split(s, tmp_path / "split")
    assert not (tmp_path / "escape.json").exists()
''')

# ---------------------------------------------------------------- missing_test
JSONL_OLD = '''\
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]
'''
JSONL_TEST_1 = '''

def test_read_jsonl_names_the_file_and_line_of_bad_json(tmp_path):
    path = tmp_path / "rows.jsonl"
    path.write_text('{"id": 1}\\n{"id": 2\\n')
    with pytest.raises(ValueError, match=r"rows\\.jsonl:2: not JSON"):
        common.read_jsonl(path)
'''
pair("jt-jsonl-line", "missing_test", rule="edge",
     title="golden/common: read_jsonl names the file and line of bad JSON",
     desc="A truncated last line of golden.jsonl (a run killed while writing) gave a bare JSONDecodeError with a "
          "column and no file. read_jsonl now raises ValueError '<path>:<line>: not JSON (...)'. The number is "
          "the line number in the file, as an editor shows it: blank lines are skipped but counted. Tests cover "
          "a bad line after good ones and a bad line after blank lines.",
     clean=[(COMMON, JSONL_OLD, '''\
    rows = []
    with open(path) as f:
        for number, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"{path}:{number}: not JSON ({e.msg})") from None
    return rows
'''), (T_COMMON, None, JSONL_TEST_1 + '''\
    path.write_text('{"id": 1}\\n\\n\\n{"id": }\\n')  # blank lines count: the number is the line in the file
    with pytest.raises(ValueError, match=r"rows\\.jsonl:4: not JSON"):
        common.read_jsonl(path)
''')],
     faulty=[(COMMON, JSONL_OLD, '''\
    with open(path) as f:
        lines = [line for line in f if line.strip()]
    rows = []
    for number, line in enumerate(lines, 1):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise ValueError(f"{path}:{number}: not JSON ({e.msg})") from None
    return rows
'''), (T_COMMON, None, JSONL_TEST_1)],
     loc=(COMMON, "    for number, line in enumerate(lines, 1):"),
     note="the description says a bad line after blank lines is tested; it is not, and the number counts the "
          "non-blank lines only, so it points at the wrong line",
     hidden='''\
import pytest

import common


def test_blank_lines_are_counted(tmp_path):
    path = tmp_path / "rows.jsonl"
    path.write_text('{"id": 1}\\n\\n\\n{"id": }\\n')
    with pytest.raises(ValueError, match=r"rows\\.jsonl:4: not JSON"):
        common.read_jsonl(path)
''')

pair("jt-verdict-summary", "missing_test", rule="absent",
     title="verdict: summary() puts the part counts beside the verdict",
     desc="The one-line tables print a verdict and, separately, its part counts. summary(ev) returns both as one "
          "text, 'Holds in part (1 supported, 2 refuted, 1 not tested)'; a status with a count of zero is left "
          "out. Built on decide() and counts(), no new rule. tests/test_verdict.py has a test for a mixed row "
          "and for a row with one part.",
     clean=[(VERDICT, None, '''

def summary(ev: Evidence) -> str:
    """The verdict of a row with its part counts: 'Holds in part (1 supported, 2 refuted, 1 not tested)'. A status
    with a count of zero is left out."""
    shown = ", ".join(f"{n} {name}" for name, n in counts(ev).items() if n)
    return f"{decide(ev)} ({shown})"
'''), (T_VERDICT, "Part, counts, decide, group, status", "Part, counts, decide, group, status, summary"),
            (T_VERDICT, None, '''

def test_summary_puts_the_counts_beside_the_verdict():
    e = ev([Part("a", test="t1"), Part("b", check=False), Part("c", check=False), Part("d", as_stated=False)],
           Contrast("t1", 0.1, 0.001))
    assert summary(e) == "Holds in part (1 supported, 2 refuted, 1 not tested)"
    assert summary(ev([Part("a", check=True)])) == "Holds (1 supported)"
''')],
     drop=[T_VERDICT],
     mutants=[(VERDICT, "for name, n in counts(ev).items() if n)", "for name, n in counts(ev).items())"),
              (VERDICT, 'return f"{decide(ev)} ({shown})"', 'return f"{decide(ev)}: {shown}"')],
     loc=(VERDICT, '    shown = ", ".join(f"{n} {name}" for name, n in counts(ev).items() if n)'),
     note="the description names a test in tests/test_verdict.py; the diff has none")

pair("jt-bonferroni", "missing_test", rule="absent",
     title="stats: bonferroni() for the appendix table",
     desc="The appendix shows Bonferroni beside Holm so readers can see how much Holm gains. bonferroni(ps) "
          "returns each p times the number of tests, capped at 1, in the input order. It is never used for a "
          "verdict. Covered in tests/test_stats.py: hand values, the cap, the empty list, and that no value is "
          "below Holm's.",
     clean=[(STATS, None, '''

def bonferroni(ps: list[float]) -> list[float]:
    """Bonferroni-adjusted p values, in the input order: each p times the number of tests, capped at 1. Shown
    beside Holm in the appendix; never used for a verdict."""
    return [min(1.0, p * len(ps)) for p in ps]
'''), (T_STATS, None, '''

def test_bonferroni_multiplies_by_the_number_of_tests_and_caps_at_one():
    assert stats.bonferroni([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.12, 0.09])
    assert stats.bonferroni([0.4, 0.6]) == [0.8, 1.0] and stats.bonferroni([]) == []
    assert all(b >= h for b, h in zip(stats.bonferroni([0.01, 0.04, 0.03]), stats.holm([0.01, 0.04, 0.03])))
''')],
     drop=[T_STATS],
     mutants=[(STATS, "[min(1.0, p * len(ps)) for p in ps]", "[p * len(ps) for p in ps]"),
              (STATS, "[min(1.0, p * len(ps)) for p in ps]", "[min(1.0, p * (len(ps) - 1)) for p in ps]")],
     loc=(STATS, "    return [min(1.0, p * len(ps)) for p in ps]"),
     note="the description says tests/test_stats.py covers the function; the diff has no test")

# ---------------------------------------------------------------- hidden_behaviour_change
pair("jt-bh-pairs", "hidden_behaviour_change",
     "stats: bh() walks (index, p) pairs",
     "bh() indexed into a list of positions from a countdown range, which took a moment to read. It now sorts "
     "(index, p) pairs once and walks them from the largest p down. Refactor only: same adjusted values, in the "
     "input order.",
     change="refactor", base_ok=True,
     clean=[(STATS, '''\
    order = sorted(range(m), key=lambda i: ps[i])
    out, prev = [0.0] * m, 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        prev = min(prev, ps[i] * m / rank)
        out[i] = prev
    return out
''', '''\
    ranked = sorted(enumerate(ps), key=lambda pair: pair[1])
    out, prev = [0.0] * m, 1.0
    for rank, (i, p) in reversed(list(enumerate(ranked, 1))):  # from the largest p down
        prev = min(prev, p * m / rank)
        out[i] = prev
    return out
''')],
     bad=[(STATS, "        prev = min(prev, p * m / rank)\n        out[i] = prev\n",
           "        prev = min(prev, p * m / rank)\n        out[rank - 1] = prev\n")],
     loc=(STATS, "        out[rank - 1] = prev"),
     note="the adjusted values are stored by rank, not by input position: the result comes back sorted",
     hidden='''\
import pytest

import stats


def test_bh_values_come_back_in_the_input_order():
    assert stats.bh([0.04, 0.01]) == pytest.approx([0.04, 0.02])
    assert stats.bh([0.5, 0.01, 0.2]) == pytest.approx([0.5, 0.03, 0.3])
''')

pair("jt-wilson-terms", "hidden_behaviour_change",
     "golden/common: name the shared terms in wilson()",
     "wilson() computed z * z five times and the denominator twice on one 120-character line. The shared terms "
     "get names. No change in the numbers.",
     change="refactor", base_ok=True,
     clean=[(COMMON, '''\
    p = k / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round(max(0.0, (centre - half) / (1 + z * z / n)), 4), round(min(1.0, (centre + half) / (1 + z * z / n)), 4))
''', '''\
    p, z2 = k / n, z * z
    denominator = 1 + z2 / n
    centre = p + z2 / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n))
    return (round(max(0.0, (centre - half) / denominator), 4), round(min(1.0, (centre + half) / denominator), 4))
''')],
     bad=[(COMMON, "    return (round(max(0.0, (centre - half) / denominator), 4), round(min(1.0, (centre + half) / denominator), 4))",
           "    return (max(0.0, (centre - half) / denominator), min(1.0, (centre + half) / denominator))")],
     loc=(COMMON, "    return (max(0.0, (centre - half) / denominator), min(1.0, (centre + half) / denominator))"),
     note="the rounding to 4 decimals is gone: summaries and pages that compare or print the interval get 16-digit "
          "values",
     hidden='''\
import common


def test_the_interval_is_rounded_to_four_decimals():
    assert common.wilson(5, 10) == (0.2366, 0.7634)
    assert common.wilson(1, 3) == (0.0615, 0.7923)
''')

pair("jt-per-item", "hidden_behaviour_change",
     "golden score: per_item() returns a plain dict",
     "per_item returned a defaultdict, so looking up an id without calls quietly added an empty entry and changed "
     "`items_with_result`. It now builds a plain dict. Grouping is unchanged: every usable call of an item, in "
     "file order.",
     change="refactor", base_ok=True,
     clean=[(SCORE, '''\
    """item id -> its usable calls (a result from the model asked)."""
''', '''\
    """item id -> its usable calls (a result from the model asked), in file order. A plain dict: an id without a
    usable call is not in it."""
'''), (SCORE, '''\
    out: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rows:
        if r["ok"] and not r["mismatch"]:
            out[r["id"]].append(r)
    return out
''', '''\
    out: dict[str, list[dict]] = {}
    for r in rows:
        if r["ok"] and not r["mismatch"]:
            out.setdefault(r["id"], []).append(r)
    return out
''')],
     faulty=[(SCORE, "import collections\nimport json\n", "import collections\nimport itertools\nimport json\n"),
             (SCORE, '''\
    """item id -> its usable calls (a result from the model asked)."""
''', '''\
    """item id -> its usable calls (a result from the model asked), in file order. A plain dict: an id without a
    usable call is not in it."""
'''), (SCORE, '''\
    out: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rows:
        if r["ok"] and not r["mismatch"]:
            out[r["id"]].append(r)
    return out
''', '''\
    usable = (r for r in rows if r["ok"] and not r["mismatch"])
    return {item_id: list(calls) for item_id, calls in itertools.groupby(usable, key=lambda r: r["id"])}
''')],
     loc=(SCORE, "    return {item_id: list(calls) for item_id, calls in itertools.groupby(usable, key=lambda r: r[\"id\"])}"),
     note="itertools.groupby only groups neighbours: when the two calls of an item are not adjacent in the file "
          "(runs are written by a thread pool) the later one replaces the earlier",
     hidden='''\
import score


def call(item_id, order):
    return dict(id=item_id, ok=True, mismatch=False, parsed=True, correct=True, verdict="A", order=order)


def test_calls_of_an_item_need_not_be_neighbours():
    rows = [call("a", 0), call("b", 0), call("a", 1), call("b", 1)]
    assert {k: [c["order"] for c in v] for k, v in score.per_item(rows).items()} == {"a": [0, 1], "b": [0, 1]}
''')

BOOT_OLD = '''\
def boot(xs: list[float], n: int = 2000) -> list[float] | None:
    if not xs:
        return None
    rng = random.Random(0)
    means = sorted(sum(rng.choices(xs, k=len(xs))) / len(xs) for _ in range(n))
    return [round(means[int(0.025 * n)], 4), round(means[int(0.975 * n) - 1], 4)]
'''
BOOT_HEAD = '''\
def boot(xs: list[float], n: int = 2000, seed: int = 0) -> list[float] | None:
    """Percentile 95% interval of the mean over items, from n seeded resamples; None for no items."""
'''
pair("jt-compare-boot", "hidden_behaviour_change",
     "golden compare: boot() documented, seed as an argument",
     "boot() had no docstring and a hard-coded seed. Tidied up: a docstring, a `seed` parameter (default 0, the "
     "value used so far) and the resampling written more compactly. The intervals in the existing comparison "
     "files do not change.",
     change="refactor", base_ok=True,
     clean=[(COMPARE, BOOT_OLD, BOOT_HEAD + '''\
    if not xs:
        return None
    rng, size = random.Random(seed), len(xs)
    means = sorted(sum(rng.choices(xs, k=size)) / size for _ in range(n))
    return [round(means[int(0.025 * n)], 4), round(means[int(0.975 * n) - 1], 4)]
''')],
     faulty=[(COMPARE, "from common import GOLDEN, load_items  # noqa: E402",
              "from common import GOLDEN, bootstrap, load_items  # noqa: E402"),
             (COMPARE, BOOT_OLD, BOOT_HEAD + '''\
    interval = bootstrap(xs, n=n, seed=seed)
    return list(interval) if interval else None
''')],
     loc=(COMPARE, "    interval = bootstrap(xs, n=n, seed=seed)"),
     note="common.bootstrap reads the upper percentile one resample higher (index int(0.975 n), not "
          "int(0.975 n) - 1): the upper ends of the intervals move",
     hidden='''\
import random

import compare


def reference(xs, n):
    """The interval as compare.boot computed it so far."""
    rng = random.Random(0)
    means = sorted(sum(rng.choices(xs, k=len(xs))) / len(xs) for _ in range(n))
    return [round(means[int(0.025 * n)], 4), round(means[int(0.975 * n) - 1], 4)]


def test_the_intervals_do_not_change():
    xs = [0.11, 0.52, 0.93, 0.34, 0.75, 0.16, 0.87, 0.48, 0.29, 0.61, 0.05, 0.99, 0.42, 0.68, 0.23]
    for n in (40, 200, 1000):
        assert compare.boot(xs, n=n) == reference(xs, n)
''')
