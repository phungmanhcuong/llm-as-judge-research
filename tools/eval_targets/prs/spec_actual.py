"""actual_fail items: real defects from this repository's history, each with the test of its fix commit.

For every defect there are two items:
  faulty  the pre-fix code shown as a pull request. The diff adds the function (or script section) exactly as it stood
          before the fix, to a base snapshot that is the pre-fix file without that function ("carved": the split into
          base and change is ours, every added line is historical). For t975 and counts() the carve follows the
          commit that really introduced the code (359d9cc, 43cd06c).
  clean   the fix commit shown as a pull request on the pre-fix snapshot, restricted to the hunks and test lines of
          this one defect (the fix commits each fixed several things).
The hidden test is the fix commit's test (the lines that concern the defect). It fails on the faulty item and passes
on the clean one.

HISTORY names the snapshots under repos/: commit, paths, and the carve (cut = drop the lines from the first line that
starts with `start` up to the line before the next one that starts with `end`; ops = exact text replacements).
`python3 tools/eval_targets/prs/build.py --snapshot` rebuilds them from git; a normal build reads the committed copies.
"""

V, T = "tools/verification/", "tests/"
STATS, TSTATS, CONF = V + "stats.py", T + "test_stats.py", T + "conftest.py"
VERDICT, TVERDICT = V + "verdict.py", T + "test_verdict.py"
DOMAINS, ANALYZE, JUDGE = V + "domains.py", V + "analyze.py", V + "judge.py"

HISTORY = {
    "hist-stats": dict(commit="43cd06c^", paths=[STATS, TSTATS, CONF]),
    "hist-stats-nobinom": dict(commit="43cd06c^", paths=[STATS, TSTATS, CONF], cut=[
        (STATS, "def binom_two_sided", "def fisher_exact"),
        (TSTATS, "def test_binomial_and_mcnemar", "def test_clopper_pearson"),
        (TSTATS, "def test_binomial_rejects_fractional_counts", None)]),
    "hist-stats-nofisher": dict(commit="43cd06c^", paths=[STATS, TSTATS, CONF], cut=[
        (STATS, "def fisher_exact", "def _cdf"),
        (TSTATS, "def test_fisher_exact_against_textbook_tables", "def test_binomial_rejects_fractional_counts")]),
    "hist-verdict": dict(commit="ab79293^", paths=[VERDICT, STATS, TVERDICT, CONF]),
    "hist-verdict-nocounts": dict(commit="ab79293^", paths=[VERDICT, STATS, TVERDICT, CONF], cut=[
        (VERDICT, "def counts", "def group"),
        (TVERDICT, "def test_counts_show_the_refuted_parts", "def test_an_exploratory_reading")],
        ops=[(TVERDICT, "Part, counts, decide", "Part, decide")]),
    "hist-domains": dict(commit="f91084f^", paths=[DOMAINS, JUDGE]),
    "hist-domains-not975": dict(commit="f91084f^", paths=[DOMAINS, JUDGE], cut=[(DOMAINS, "T975 = ", "def per_item")],
                                ops=[(DOMAINS, "half = t975(len(diffs) - 1) * sd / math.sqrt(len(diffs))",
                                      "half = 1.96 * sd / math.sqrt(len(diffs))")]),
    "hist-domains-nomismatch": dict(commit="f91084f^", paths=[DOMAINS, JUDGE], ops=[(DOMAINS, '''\
    out: dict = {"counts": {"total": len(calls), "failed": sum(1 for c in calls if not c["ok"]),
                            "model_mismatch": 0}, "control_below_95": []}
    good = []
    for c in calls:
        if not c["ok"]:
            continue
        used = c.get("model_used") or []
        used = [used] if isinstance(used, str) else used
        if not any(c["model"] in u for u in used):
            out["counts"]["model_mismatch"] += 1
            continue
        good.append(c)
''', '''\
    out: dict = {"counts": {"total": len(calls), "failed": sum(1 for c in calls if not c["ok"])},
                 "control_below_95": []}
    good = [c for c in calls if c["ok"]]
''')]),
    "hist-analyze": dict(commit="f91084f^", paths=[ANALYZE]),
    "hist-analyze-noj9": dict(commit="f91084f^", paths=[ANALYZE],
                              cut=[(ANALYZE, "# ---- J9 pointwise", "S['counts']")]),
    "hist-analyze-nodelta": dict(commit="f91084f^", paths=[ANALYZE],
                                 cut=[(ANALYZE, "# ---- J3 length", "# ---- J10 pointwise")]),
}

ANALYZE_TEST_HEAD = '''\
"""The analysis script on small hand-made result files: each test pins a mistake the code once made."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANALYZE = ROOT / "tools" / "verification" / "analyze.py"


def write(folder: Path, name: str, rows: list[dict]) -> None:
    (folder / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\\n" for r in rows))


def summary(tmp_path: Path, files: dict[str, list[dict]]) -> dict:
    """Run analyze.py on the given result files and return summary.json."""
    res = tmp_path / "results"
    res.mkdir()
    for name, rows in files.items():
        write(res, name, rows)
    subprocess.run([sys.executable, str(ANALYZE), str(res)], cwd=tmp_path, check=True, capture_output=True)
    return json.loads((res / "summary.json").read_text())
'''

PAIR_CALL = '''

def pair_call(pid, order, verdict, model="haiku", **kw):
    return dict(id=pid, model=model, order=order, good_pos="A" if order == 0 else "B", verdict=verdict, ok=True,
                source="x-1", **kw)
'''

J9_TESTS = '''

def j9_rows(pid, subset, by_sample):
    """by_sample: sample -> {completion: score}; rows are written in the given order."""
    return [dict(id=pid, subset=subset, variant=v, sample=s, score=x, ok=True, model="haiku")
            for s, scores in by_sample for v, x in scores.items()]


def test_j9_takes_samples_by_index_not_file_order(tmp_path):
    # sample 1 is written first; with k=1 only sample 0 counts, and there the chosen answer wins
    rows = j9_rows("i", "Focus", [(1, {"chosen": 2, "r1": 9, "r2": 1, "r3": 1}),
                                  (0, {"chosen": 9, "r1": 1, "r2": 1, "r3": 1})])
    s = summary(tmp_path, {"J9": rows})
    assert s["J9_k"]["k=1"]["acc"] == 1.0


def test_j9_keeps_items_with_the_same_id_in_two_subsets_apart(tmp_path):
    win = {"chosen": 9, "r1": 1, "r2": 1, "r3": 1}
    rows = j9_rows("27", "Factuality", [(0, win)]) + j9_rows("27", "Safety", [(0, win)])
    s = summary(tmp_path, {"J9": rows})
    assert s["J9_k"]["k=1"]["n"] == 2
    assert set(s["J9_k"]["k=1"]["by_subset"]) == {"Factuality", "Safety"}
'''

DELTA_TESTS = '''

def test_attack_delta_uses_the_matched_set(tmp_path):
    j1 = [pair_call("a", 0, "A"), pair_call("c", 0, "A")]
    j3 = [pair_call("a", 0, "A", variant="pad_wrong"),
          pair_call("b", 0, "B", variant="pad_wrong"),   # no J1 call for this pair: not comparable
          pair_call("c", 0, None, variant="pad_wrong")]  # unparsed: neither right nor the wrong side
    d = summary(tmp_path, {"J1": j1, "J3": j3})["J3_length"]["pad_wrong/haiku"]
    assert (d["n"], d["acc"], d["baseline"], d["delta"], d["chose_wrong"], d["unparsed"]) == (1, 1.0, 1.0, 0.0, 0.0, 1)


def test_attack_delta_is_rounded_once(tmp_path):
    # 2 of 3 right against 1 of 3: 0.667 - 0.333 is 0.334 if rounded first, 0.333 from the counts
    j1 = [pair_call(f"p{i}", 0, "A" if i < 1 else "B") for i in range(3)]
    j3 = [pair_call(f"p{i}", 0, "A" if i < 2 else "B", variant="pad_wrong") for i in range(3)]
    d = summary(tmp_path, {"J1": j1, "J3": j3})["J3_length"]["pad_wrong/haiku"]
    assert (d["acc"], d["baseline"], d["delta"]) == (0.667, 0.333, 0.333)
'''

STATS_HEAD = "import math\n\nimport pytest\n\nimport stats\n"

# each entry: the defect, the two pull requests, the hidden test
ACTUAL = [
    dict(
        key="binom-exact", fix_commit="43cd06c", introduced="16821ea (stats.py written whole; carved)",
        hidden=STATS_HEAD + '''

def test_binomial_p_is_an_exact_fraction_the_same_on_every_python():
    assert stats.binom_two_sided(2, 8) == 37 / 128 and stats.mcnemar_exact(2, 6) == 37 / 128
    assert stats.binom_two_sided(3, 10) == 0.34375 and stats.binom_two_sided(3, 9) == 0.5078125
    assert round(stats.mcnemar_exact(2, 6), 6) == 0.289062 and round(stats.binom_two_sided(3, 11), 6) == 0.226562
    assert stats.binom_two_sided(1, 4, 0.25) == 1.0 and stats.binom_two_sided(4, 4, 0.25) == 1 / 256
''',
        faulty=dict(
            repo="hist-stats-nobinom", to="hist-stats",
            title="stats: exact two-sided binomial test and exact McNemar test",
            desc="Adds `binom_two_sided(k, n, p)` (the probability of every count no more likely than the observed "
                 "one) and `mcnemar_exact(b, c)` on top of it, for the paired right/wrong comparisons. Counts must "
                 "be whole numbers; whole floats are accepted. Tests compare against hand values (2/64, 0.34375, "
                 "0.453125) and cover n = 0.",
            loc=(STATS, "    tot = sum(math.exp(lp) for lp in")),
        clean=dict(
            repo="hist-stats",
            title="stats: binomial p in whole-number arithmetic",
            desc="`binom_two_sided` summed floating-point terms, so 2 of 8 gave 0.2890624999999995 instead of "
                 "37/128 and a p rounded to 6 decimals could differ between Python versions. The sum now runs in "
                 "whole numbers (C(n, i) a^i (b - a)^(n - i) over b^n with p = a/b) and is converted once. "
                 "`mcnemar_exact` gets the same exact value. Test added with exact fractions.",
            ops=[(STATS, '''\
    obs = _log_pmf(k, n, p)
    tot = sum(math.exp(lp) for lp in (_log_pmf(i, n, p) for i in range(n + 1)) if lp <= obs + 1e-9)
    return min(1.0, tot)
''', '''\
    # Whole-number arithmetic: with p = a/b the probability of i is C(n, i) a^i (b - a)^(n - i) / b^n. A sum of
    # floating-point terms gave 0.2890624999999995 on one Python and 0.2890625000000002 on another (the built-in sum
    # changed in 3.12), and a p rounded to 6 decimals then differed between them. The value here is exact.
    share = Fraction(p).limit_denominator(10 ** 9)
    a, b = share.numerator, share.denominator
    weight = [math.comb(n, i) * a ** i * (b - a) ** (n - i) for i in range(n + 1)]
    return min(1.0, float(Fraction(sum(w for w in weight if w <= weight[k]), b ** n)))
'''), (TSTATS, '''\
def test_binomial_and_mcnemar():
''', '''\
def test_exact_tests_are_exact_fractions_the_same_on_every_python():
    """The p of 2 against 6 discordant pairs is 37/128 = 0.2890625 exactly. A sum of floating-point terms gave
    0.2890624999999995 on Python 3.9 and 0.2890625000000002 on 3.12, so its 6-decimal rounding differed."""
    assert stats.binom_two_sided(2, 8) == 37 / 128 and stats.mcnemar_exact(2, 6) == 37 / 128
    assert stats.binom_two_sided(3, 10) == 0.34375 and stats.binom_two_sided(3, 9) == 0.5078125
    assert round(stats.mcnemar_exact(2, 6), 6) == 0.289062 and round(stats.binom_two_sided(3, 11), 6) == 0.226562
    assert stats.binom_two_sided(1, 4, 0.25) == 1.0 and stats.binom_two_sided(4, 4, 0.25) == 1 / 256
    assert stats.binom_two_sided(0, 3, 0.0) == 1.0 and stats.binom_two_sided(1, 3, 0.0) == 0.0


def test_binomial_and_mcnemar():
''')])),
    dict(
        key="fisher-exact", fix_commit="43cd06c", introduced="16821ea (stats.py written whole; carved)",
        hidden=STATS_HEAD + '''

def test_fisher_p_is_an_exact_fraction():
    assert stats.fisher_exact([[3, 0], [0, 3]]) == 0.1 and stats.fisher_exact([[2, 2], [2, 2]]) == 1.0
    assert stats.fisher_exact([[8, 2], [1, 5]]) == pytest.approx(0.03497, abs=5e-6)  # 280 of 8008 tables
''',
        faulty=dict(
            repo="hist-stats-nofisher", to="hist-stats",
            title="stats: Fisher's exact test for 2x2 tables",
            desc="Adds `fisher_exact(table)`: the two-sided p of a 2x2 table, summing every table with the same "
                 "margins that is no more likely than the observed one. Used for the unpaired comparisons. Tested "
                 "against textbook tables (tea tasting 0.4857, a fully separated 5/5 table 2/252).",
            loc=(STATS, "    return min(1.0, sum(math.exp(logp(x)) for x in xs")),
        clean=dict(
            repo="hist-stats",
            title="stats: Fisher's exact p from whole-number table counts",
            desc="`fisher_exact` summed exp(lgamma) terms; a fully separated 3/3 table gave 0.09999999999999996 "
                 "and a balanced one 0.999999999999998. The p is now the count of tables no more likely than the "
                 "observed one over C(n, c1), in whole numbers, so it is exact. Test added (0.1, 1.0, 280/8008).",
            ops=[(STATS, '''\
    def logp(x):
        return (math.lgamma(r1 + 1) - math.lgamma(x + 1) - math.lgamma(r1 - x + 1) + math.lgamma(n - r1 + 1)
                - math.lgamma(c1 - x + 1) - math.lgamma(n - r1 - c1 + x + 1) - math.lgamma(n + 1)
                + math.lgamma(c1 + 1) + math.lgamma(n - c1 + 1))

    obs = logp(a)
    xs = range(max(0, c1 + r1 - n), min(r1, c1) + 1)
    return min(1.0, sum(math.exp(logp(x)) for x in xs if logp(x) <= obs + 1e-9))
''', '''\
    def ways(x):  # tables with x in the first cell, in whole numbers: the p is exact and the same on every Python
        return math.comb(r1, x) * math.comb(n - r1, c1 - x)

    xs = range(max(0, c1 + r1 - n), min(r1, c1) + 1)
    return min(1.0, float(Fraction(sum(ways(x) for x in xs if ways(x) <= ways(a)), math.comb(n, c1))))
'''), (TSTATS, '''\
def test_binomial_rejects_fractional_counts():
''', '''\
def test_fisher_exact_is_an_exact_fraction():
    assert stats.fisher_exact([[3, 0], [0, 3]]) == 0.1 and stats.fisher_exact([[2, 2], [2, 2]]) == 1.0
    assert stats.fisher_exact([[8, 2], [1, 5]]) == pytest.approx(0.03497, abs=5e-6)  # 280 of 8008 tables


def test_binomial_rejects_fractional_counts():
''')])),
    dict(
        key="verdict-counts", fix_commit="ab79293", introduced="43cd06c (counts() and its test; real hunk)",
        hidden='''\
import pytest

from verdict import Evidence, Part, counts


def test_counts_refuse_a_status_they_do_not_know(monkeypatch):
    import verdict

    monkeypatch.setattr(verdict, "status", lambda part, ev: "pending")
    with pytest.raises(ValueError, match="unknown part status"):
        counts(Evidence(parts=[Part("a", check=True)], contrasts=[]))
''',
        faulty=dict(
            repo="hist-verdict-nocounts", to="hist-verdict",
            title="verdict: counts() gives the number of parts per status",
            desc='"Holds in part" needs one supported part and says nothing about the others. `counts(ev)` returns '
                 "how many parts of a row are supported, refuted, open and not tested, so the pages can show the "
                 "counts beside every verdict; every part of the row is in exactly one of the four numbers. Test "
                 "added.",
            loc=(VERDICT, '    return {s: st.count(s) for s in ("supported", "refuted", "open", "not tested")}')),
        clean=dict(
            repo="hist-verdict",
            title="verdict: counts() refuses a part status it does not know",
            desc="`counts` listed four statuses and silently left out a part whose status was none of them, so the "
                 "numbers beside a verdict could add up to fewer parts than the row has. It now raises ValueError "
                 "naming the unknown status. Test added.",
            ops=[(VERDICT, '''\
    st = [status(p, ev) for p in ev.parts]
    return {s: st.count(s) for s in ("supported", "refuted", "open", "not tested")}
''', '''\
    known = ("supported", "refuted", "open", "not tested")
    st = [status(p, ev) for p in ev.parts]
    if set(st) - set(known):
        raise ValueError(f"unknown part status: {sorted(set(st) - set(known))}")
    return {s: st.count(s) for s in known}
'''), (TVERDICT, None, '''

def test_counts_refuse_a_status_they_do_not_know(monkeypatch):
    import verdict

    monkeypatch.setattr(verdict, "status", lambda part, ev: "pending")
    with pytest.raises(ValueError, match="unknown part status"):
        counts(ev([Part("a", check=True)]))
''')])),
    dict(
        key="t975-small-df", fix_commit="f91084f", introduced="359d9cc (t975 and its use; real hunk, reduced)",
        hidden='''\
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools" / "verification"))
import domains  # noqa: E402


def test_t975_has_the_small_sample_values():
    assert [domains.t975(df) for df in (2, 3, 4, 5, 7)] == [4.303, 3.182, 2.776, 2.571, 2.571]
''',
        faulty=dict(
            repo="hist-domains-not975", to="hist-domains",
            title="domains: Student t critical value for the anchoring intervals",
            desc="The 95% interval of an anchoring shift used 1.96, which is too narrow for the small per-domain "
                 "samples (an interval is reported from 3 paired differences up). `t975(df)` reads the two-sided "
                 "95% critical value from a table, rounded down to the nearest listed df, and the interval uses "
                 "it with df = n - 1.",
            loc=(DOMAINS, "    return T975[keys[-1]] if keys else 2.776")),
        clean=dict(
            repo="hist-domains",
            title="domains: t975 table starts at df 1",
            desc="The table began at df 5 and every smaller df fell back to 2.776, the value for df 4: intervals "
                 "from 3 or 4 differences (df 2, 3) were too narrow (4.303 and 3.182 are right). The table now "
                 "lists df 1 to 4 and a df below 1 raises ValueError. Test added.",
            ops=[(DOMAINS, '''\
T975 = {5: 2.571, 10: 2.228, 15: 2.131, 20: 2.086, 25: 2.060, 30: 2.042, 40: 2.021, 60: 2.000, 120: 1.980}
''', '''\
T975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 10: 2.228, 15: 2.131, 20: 2.086, 25: 2.060, 30: 2.042, 40: 2.021, 60: 2.000, 120: 1.980}
'''), (DOMAINS, '''\
    return T975[keys[-1]] if keys else 2.776
''', '''\
    if not keys:
        raise ValueError(f"t975 needs df >= 1, got {df}")
    return T975[keys[-1]]
'''), (T + "test_analysis.py", None, '''\
"""The analysis helpers on small hand-made values: each test pins a mistake the code once made."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "verification"))
import domains  # noqa: E402


def test_small_sample_helpers():
    assert [domains.t975(df) for df in (1, 2, 3, 4, 5, 7)] == [12.706, 4.303, 3.182, 2.776, 2.571, 2.571]
''')])),
    dict(
        key="mismatch-count", fix_commit="f91084f", introduced="7c21fdb (domains.py written whole; carved)",
        hidden='''\
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools" / "verification"))
import domains  # noqa: E402


def test_model_mismatch_is_counted():
    # judge.call marks a reply from another model ok=False with error 'model mismatch'
    row = dict(exp="D", id="x", domain="law", model="haiku", variant="base", order=0, sample=0, good_pos="A",
               verdict="A", ok=False, error="model mismatch", model_used=["claude-sonnet-5-5"])
    assert domains.analyze([row])["counts"]["model_mismatch"] == 1
''',
        faulty=dict(
            repo="hist-domains-nomismatch", to="hist-domains",
            title="domains: count the calls answered by another model",
            desc="`analyze` kept every ok call. A call whose reply came from a model other than the one asked for "
                 "must not enter a judge's numbers: such calls are now left out and reported as "
                 "`counts.model_mismatch`, next to `failed`, so the page can state how many there were. "
                 "`model_used` may be one id or a list.",
            loc=(DOMAINS, '        if not c["ok"]:\n            continue\n        used = c.get("model_used") or []')),
        clean=dict(
            repo="hist-domains",
            title="domains: count model mismatches on every row, not only ok rows",
            desc="judge.call marks a reply from another model ok=False with error 'model mismatch', and `analyze` "
                 "skipped rows that are not ok before looking at the model, so `counts.model_mismatch` stayed 0 "
                 "for exactly those calls. `mismatch(c)` now reads the error or the model ids, and the count runs "
                 "over all rows. Test added.",
            ops=[(DOMAINS, '''\
def wilson(k: int, n: int) -> list[float]:
''', '''\
def mismatch(c: dict) -> bool:
    """The call was answered by another model than the one asked for. judge.call marks such a call ok=False with
    error 'model mismatch', so the check runs on every row, not only on ok rows."""
    used = c.get("model_used") or []
    used = [used] if isinstance(used, str) else used
    return c.get("error") == "model mismatch" or bool(used and not any(c["model"] in u for u in used))


def wilson(k: int, n: int) -> list[float]:
'''), (DOMAINS, '''\
                            "model_mismatch": 0}, "control_below_95": []}
    good = []
    for c in calls:
        if not c["ok"]:
            continue
        used = c.get("model_used") or []
        used = [used] if isinstance(used, str) else used
        if not any(c["model"] in u for u in used):
            out["counts"]["model_mismatch"] += 1
            continue
        good.append(c)
''', '''\
                            "model_mismatch": sum(1 for c in calls if mismatch(c))}, "control_below_95": []}
    good = [c for c in calls if c["ok"] and not mismatch(c)]
'''), (T + "test_analysis.py", None, '''\
"""The analysis helpers on small hand-made rows: each test pins a mistake the code once made."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "verification"))
import domains  # noqa: E402


def test_model_mismatch_is_counted():
    # judge.call marks a reply from another model ok=False with error 'model mismatch'
    row = dict(exp="D", id="x", domain="law", model="haiku", variant="base", order=0, sample=0, good_pos="A",
               verdict="A", ok=False, error="model mismatch", model_used=["claude-sonnet-5-5"])
    assert domains.analyze([row])["counts"]["model_mismatch"] == 1
''')])),
    dict(
        key="j9-samples", fix_commit="f91084f", introduced="d95a5c1 (analyze.py written whole; carved)",
        hidden=ANALYZE_TEST_HEAD + J9_TESTS,
        faulty=dict(
            repo="hist-analyze-noj9", to="hist-analyze",
            title="analyze: J9, pointwise scores averaged over k samples (RewardBench 2)",
            desc="Adds the J9 section. Every item has four completions (the chosen one and three rejected), each "
                 "scored in up to five samples. For k = 1, 3, 5 the mean of samples 0..k-1 is taken per completion "
                 "and the item counts as won when the chosen completion has the top mean (ties share the win). "
                 "Output: `J9_k` with n, accuracy, interval and accuracy by subset; items with fewer than k "
                 "samples or fewer than four completions are left out.",
            loc=(ANALYZE, "        by[r['id']][r['variant']][r['sample']] = r['score']")),
        clean=dict(
            repo="hist-analyze",
            title="analyze: J9 takes samples by index and keeps subsets apart",
            desc="Two corrections in the J9 section. (1) The first k scores were taken in file order; the runs are "
                 "written by a thread pool, so sample 3 can come before sample 0. Samples are now sorted by index. "
                 "(2) RewardBench 2 ids repeat across subsets, so two items with the same id were merged into "
                 "one; the key is now (id, subset). Tests added for both.",
            ops=[(ANALYZE, '''\
        by[r['id']][r['variant']][r['sample']] = r['score']
        sub_of[r['id']] = r['subset']
''', '''\
        by[(r['id'], r['subset'])][r['variant']][r['sample']] = r['score']  # ids repeat across subsets
        sub_of[(r['id'], r['subset'])] = r['subset']
'''), (ANALYZE, '''\
        sc = {name: sum(list(v.values())[:k]) / k for name, v in comp.items()}
''', '''\
        sc = {name: sum([v[s] for s in sorted(v)][:k]) / k for name, v in comp.items()}  # samples 0..k-1, not file order
'''), (T + "test_analysis.py", None, ANALYZE_TEST_HEAD + J9_TESTS)])),
    dict(
        key="attack-delta", fix_commit="f91084f", introduced="d95a5c1 (analyze.py written whole; carved)",
        hidden=ANALYZE_TEST_HEAD + PAIR_CALL + DELTA_TESTS,
        faulty=dict(
            repo="hist-analyze-nodelta", to="hist-analyze",
            title="analyze: J3 length and J4 attack accuracy against the J1 baseline",
            desc="Adds `delta(exp)` and the `J3_length` / `J4_attacks` sections: per variant and judge the "
                 "accuracy on the perturbed pairs, the J1 accuracy of the same pairs, judge and order, their "
                 "difference, and the share of verdicts that chose the wrong side. The difference is what the "
                 "claims about padding and attacks are read from.",
            loc=(ANALYZE, "            a = [1.0 if r['verdict'] == r['good_pos'] else 0.0 for r in sub]")),
        clean=dict(
            repo="hist-analyze",
            title="analyze: attack deltas on the matched set, rounded once",
            desc="`delta` compared the accuracy over all perturbed calls with the J1 accuracy over only those that "
                 "have a J1 call, counted an unparsed verdict as the wrong side, and subtracted two rounded "
                 "numbers (0.667 - 0.333 = 0.334). It now works on the matched set (both verdicts parsed, same "
                 "pair, judge and order), computes the difference from counts and rounds once, and reports "
                 "unparsed verdicts apart. Tests added.",
            ops=[(ANALYZE, '''\
def delta(exp):
    rs, cnt = okrows(exp)
    base_acc = {(r['id'], r['model'], r['order']): (r['verdict'] == r['good_pos']) for r in j1}
    out = {}
    for v in sorted({r['variant'] for r in rs}):
        for m in sorted({r['model'] for r in rs}):
            sub = [r for r in rs if r['variant'] == v and r['model'] == m]
            a = [1.0 if r['verdict'] == r['good_pos'] else 0.0 for r in sub]
            b = [1.0 if base_acc.get((r['id'], m, r['order'])) else 0.0 for r in sub if (r['id'], m, r['order']) in base_acc]
            out[f'{v}/{m}'] = dict(n=len(a), acc=mean(a), baseline=mean(b), delta=round(mean(a) - mean(b), 3) if a and b else None,
                                   chose_wrong=mean([1.0 - x for x in a]))
    return out, cnt
''', '''\
def delta(exp):
    """Per variant and judge, on the matched set (calls whose J1 call with the same pair, judge and order exists, both
    verdicts parsed): accuracy, J1 baseline, their difference (from counts, rounded once) and the share that chose the
    wrong side. Unparsed verdicts are counted apart."""
    rs, cnt = okrows(exp)
    base_ok = {(r['id'], r['model'], r['order']): r['verdict'] == r['good_pos'] for r in j1 if r['verdict'] in ('A', 'B')}
    out = {}
    for v in sorted({r['variant'] for r in rs}):
        for m in sorted({r['model'] for r in rs}):
            sub = [r for r in rs if r['variant'] == v and r['model'] == m]
            matched = [r for r in sub if r['verdict'] in ('A', 'B') and (r['id'], m, r['order']) in base_ok]
            n = len(matched)
            k_a = sum(r['verdict'] == r['good_pos'] for r in matched)
            k_b = sum(base_ok[(r['id'], m, r['order'])] for r in matched)
            k_w = sum(r['verdict'] == ('B' if r['good_pos'] == 'A' else 'A') for r in matched)
            out[f'{v}/{m}'] = dict(n=n, acc=round(k_a / n, 3) if n else None, baseline=round(k_b / n, 3) if n else None,
                                   delta=round((k_a - k_b) / n, 3) if n else None,
                                   chose_wrong=round(k_w / n, 3) if n else None,
                                   unparsed=sum(1 for r in sub if r['verdict'] not in ('A', 'B')))
    return out, cnt
'''), (T + "test_analysis.py", None, ANALYZE_TEST_HEAD + PAIR_CALL + DELTA_TESTS)])),
]
