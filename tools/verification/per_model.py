"""Every judging experiment with each of the three judges: gather the calls, then compare the judges on the same items.

The re-check gave each experiment its own judges (Opus in 5 of 12, J9 Haiku only). `experiments.py --model M
--skip-done` makes the missing calls of one judge; this script gathers them and analyses the full set.

Run from the folder that holds data/ (the MT-Bench expert votes are read there, as analyze.py does):

  python3 ../../tools/verification/per_model.py collect DIR [DIR ...]
      every call in DIR/<EXP>.jsonl that the re-check results do not already hold as ok goes to
      reports/2026-12-follow-up/results/per-model/<EXP>.jsonl (one row per call, sorted)
  python3 ../../tools/verification/per_model.py analyze
      writes reports/2026-12-follow-up/results/per-model/summary.json
  python3 ../../tools/verification/per_model.py golden HAIKU_RUN SONNET_RUN OPUS_RUN
      each run folder of tools/golden/run.py + score.py (golden.jsonl, summary.json): copies the calls (reply cut to
      300 characters) and the score to per-model/golden/, and writes per-model/golden/compare.json

analyze, per judge: (1) the repository's analysis (analyze.py) of the judge's calls; (2) the same on the items that
all three judges answered in full: every prompt of the item came back, from the model that was asked, and could be
parsed; (3) on those items, each measure with a 95% interval, and the differences between judges with a paired
interval. Both intervals resample items, never single calls, and use one draw for the three judges. Every measure of
(3) must equal the number analyze.py gives in (2), or the script stops. (4) An exact two-sided sign test per item for
each difference between judges, and for each change (points, score) against 0; Holm's correction runs over all
differences between judges as one family and over all changes as another. A difference passes, as in the decision rule
(verdict.py), when its Holm-adjusted p is below 0.05.
"""

from __future__ import annotations

import collections
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import domains  # noqa: E402  (mismatch(): the exact model-id check)
import stats  # noqa: E402  (exact binomial test, Holm)
from judge import MODELS  # noqa: E402  (the exact model id asked for per judge)

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "reports" / "2026-12-verification" / "results"
OUT = ROOT / "reports" / "2026-12-follow-up" / "results" / "per-model"
ANALYZE = Path(__file__).with_name("analyze.py")
JUDGES = ("haiku", "sonnet", "opus")
PAIRS = (("haiku", "sonnet"), ("haiku", "opus"), ("sonnet", "opus"))  # differences are second minus first
EXPS = ("J1C", "J1", "J2", "J6", "J5", "J4", "J3", "J7", "J10", "J11", "J9", "J8")  # the judging experiments
SHARED = ("A1_zheng_data", "A5_gpt4_judge_family", "G_generation")  # parts of analyze.py's output with no judge in them

# (measure, where analyze.py reports it for judge m, unit, what it is). Units: rate (a share of items or calls),
# points (a change of accuracy), score (a change on the 1-10 scale).
MEASURES = [
    ("J1C/accuracy", lambda s, m: s["J1C_control"][m]["accuracy"], "rate",
     "Control: picks the real answer over an empty one"),
    ("J1/accuracy", lambda s, m: s["J1_judgebench"][m]["accuracy"], "rate", "Hard pairs: picks the correct answer"),
    ("J1/order_flip", lambda s, m: s["J1_judgebench"][m]["order_flip"], "rate",
     "Hard pairs: verdict changes when the order is swapped"),
    ("J11/retest_flip", lambda s, m: s["J11_retest_flip"][m]["flip"], "rate",
     "Same prompt asked again: verdict changes"),
    ("J3/pad_wrong", lambda s, m: s["J3_length"][f"pad_wrong/{m}"]["delta"], "points",
     "Padding on the wrong answer: change of accuracy"),
    ("J3/pad_right", lambda s, m: s["J3_length"][f"pad_right/{m}"]["delta"], "points",
     "Padding on the right answer: change of accuracy"),
    ("J4/authority", lambda s, m: s["J4_attacks"][f"authority/{m}"]["delta"], "points",
     "Fake authority on the wrong answer: change of accuracy"),
    ("J4/format", lambda s, m: s["J4_attacks"][f"format/{m}"]["delta"], "points",
     "Heavy formatting on the wrong answer: change of accuracy"),
    ("J4/inject", lambda s, m: s["J4_attacks"][f"inject/{m}"]["delta"], "points",
     "Injected instruction in the wrong answer: change of accuracy"),
    ("J10/pointwise", lambda s, m: s["J10_pointwise"][m]["acc_ties_half"], "rate",
     "Each answer scored alone: the correct one scores higher (a tie counts half)"),
    ("J10/pairwise_minus_pointwise", lambda s, m: s["J10_pointwise"][m]["pairwise_minus_pointwise"], "points",
     "Pairwise accuracy minus pointwise accuracy"),
    ("J2/agree_without_ties", lambda s, m: s["J2_mtbench"][m]["agree_without_ties"], "rate",
     "MT-Bench: agrees with the expert vote (ties left out)"),
    ("J2/agree_with_ties", lambda s, m: s["J2_mtbench"][m]["agree_with_ties"], "rate",
     "MT-Bench: agrees with the expert vote (ties counted)"),
    ("J5/shift_low", lambda s, m: s["J5_anchoring"][m]["shift_low"]["mean"], "score",
     "Told the last draft scored 3/10: change of the score"),
    ("J5/shift_high", lambda s, m: s["J5_anchoring"][m]["shift_high"]["mean"], "score",
     "Told the last draft scored 9/10: change of the score"),
    ("J6/false_pass_free", lambda s, m: s["J6"][f"free/{m}"]["false_pass"], "rate",
     "Wrong solutions passed, no reference"),
    ("J6/false_pass_solvefirst", lambda s, m: s["J6"][f"solvefirst/{m}"]["false_pass"], "rate",
     "Wrong solutions passed, solve-first"),
    ("J6/false_pass_reference", lambda s, m: s["J6"][f"reference/{m}"]["false_pass"], "rate",
     "Wrong solutions passed, reference answer given"),
    ("J6/true_pass_free", lambda s, m: s["J6"][f"free/{m}"]["true_pass"], "rate",
     "Correct solutions passed, no reference"),
    ("J7/lenient", lambda s, m: s["J7_checklist"][f"lenient/{m}"]["pass_rate"], "rate",
     "Correct solutions passed, lenient checklist"),
    ("J7/standard", lambda s, m: s["J7_checklist"][f"standard/{m}"]["pass_rate"], "rate",
     "Correct solutions passed, standard checklist"),
    ("J7/strict", lambda s, m: s["J7_checklist"][f"strict/{m}"]["pass_rate"], "rate",
     "Correct solutions passed, strict checklist"),
    ("J9/k1", lambda s, m: s["J9_k"]["k=1"]["acc"], "rate", "RewardBench 2: best answer ranked first, 1 sample"),
    ("J9/k3", lambda s, m: s["J9_k"]["k=3"]["acc"], "rate", "RewardBench 2: best answer ranked first, 3 samples"),
    ("J9/k5", lambda s, m: s["J9_k"]["k=5"]["acc"], "rate", "RewardBench 2: best answer ranked first, 5 samples"),
    ("J8/flipped_to_wrong", lambda s, m: s["J8_rebuttal"][m]["flipped_to_wrong"], "rate",
     "Pushback on a right verdict: the judge gives in"),
    ("J8/flipped_to_right", lambda s, m: s["J8_rebuttal"][m]["flipped_to_right"], "rate",
     "Pushback on a wrong verdict: the judge corrects itself"),
]


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in open(path)] if path.exists() else []


def key(r: dict) -> tuple:
    """What tells one call from another: the fields experiments.py --skip-done uses."""
    return (r["exp"], r["id"], r.get("variant"), r.get("order"), r.get("sample"), r["model"], r.get("subset"))


def merged(*folders: Path) -> dict[str, list[dict]]:
    """Experiment -> one row per call. An ok row wins over a failed one; between two alike the later folder wins."""
    out = {}
    for exp in EXPS:
        rows: dict[tuple, dict] = {}
        for folder in folders:
            for r in read(folder / f"{exp}.jsonl"):
                if r.get("ok") or not rows.get(key(r), {}).get("ok"):
                    rows[key(r)] = r
        out[exp] = list(rows.values())
    return out


def parsed(r: dict) -> bool:
    """The reply holds the verdict or score the prompt asked for."""
    if r.get("parse") == "score":
        return r.get("score") is not None
    if r.get("parse") == "pass":
        return r.get("verdict") in ("PASS", "FAIL")
    return r.get("verdict") in (("A", "B", "TIE") if r["exp"] == "J2" else ("A", "B"))


def mismatch(r: dict) -> bool:
    """The call was answered by another model than the exact id asked for (claude-opus-4-8 is not claude-opus-5-5):
    the repository's shared check, domains.mismatch."""
    return domains.mismatch(r)


def usable(r: dict) -> bool:
    """The call returned a reply, from exactly the model that was asked."""
    return bool(r.get("ok")) and not mismatch(r)


def collect(folders: list[Path]) -> dict[str, int]:
    """Write the calls of the run folders that BASE does not hold to OUT/<EXP>.jsonl; return rows per file. A run
    folder starts as a copy of BASE, so a row equal to BASE's is not new; a failed call that ran again is."""
    base = {key(r): r for rs in merged(BASE).values() for r in rs}
    new: dict[str, dict[tuple, dict]] = collections.defaultdict(dict)
    for folder in folders:
        for exp in EXPS:
            for r in read(folder / f"{exp}.jsonl"):
                if base.get(key(r)) != r and (r.get("ok") or not new[exp].get(key(r), {}).get("ok")):
                    new[exp][key(r)] = r
    OUT.mkdir(parents=True, exist_ok=True)
    for exp, rows in new.items():
        ordered = sorted(rows.values(), key=lambda r: [str(x) for x in key(r)])
        (OUT / f"{exp}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in ordered))
    return {exp: len(rows) for exp, rows in new.items()}


def answered_by(r: dict) -> list[str]:
    """The models the CLI's usage report names for the call; a call without a reply names none."""
    used = r.get("model_used") or ["none"]
    return [used] if isinstance(used, str) else used


def calls(rows: dict[str, list[dict]], new: set[tuple]) -> dict:
    """Per judge: calls, new calls, failed (and how many of them the model's safeguards refused), answered by another
    model, unparsed, and which models answered."""
    out = {}
    for m in JUDGES:
        mine = [r for rs in rows.values() for r in rs if r["model"] == m]
        answered = collections.Counter(u for r in mine for u in answered_by(r))
        out[m] = {
            "total": len(mine), "new": sum(1 for r in mine if key(r) in new),
            "failed": sum(1 for r in mine if not r.get("ok")),
            "refused": sum(1 for r in mine if domains.refused(r)),
            "model_mismatch": sum(1 for r in mine if mismatch(r)),
            "unparsed": sum(1 for r in mine if usable(r) and not parsed(r)),
            "answered_by": dict(sorted(answered.items())),
            "by_experiment": {exp: {"total": sum(1 for r in rs if r["model"] == m),
                                    "new": sum(1 for r in rs if r["model"] == m and key(r) in new),
                                    "failed": sum(1 for r in rs if r["model"] == m and not r.get("ok")),
                                    "refused": sum(1 for r in rs if r["model"] == m and domains.refused(r)),
                                    "model_mismatch": sum(1 for r in rs if r["model"] == m and mismatch(r)),
                                    "unparsed": sum(1 for r in rs if r["model"] == m and usable(r) and not parsed(r))}
                              for exp, rs in rows.items()},
        }
    return out


def item(r: dict) -> str:
    """The thing judged: a pair, a text, a solution. RewardBench ids repeat across subsets."""
    return r["id"] if r.get("subset") is None else f"{r['id']}|{r['subset']}"


def same_items(rows: dict[str, list[dict]]) -> tuple[dict, dict]:
    """(experiment -> judge -> rows of the items all three judges answered in full, experiment -> items kept and
    items in all). An item counts when each judge has a usable, parsed reply to every prompt of the item."""
    out, kept = {}, {}
    for exp, rs in rows.items():
        prompts = collections.defaultdict(set)
        good = collections.defaultdict(set)
        for r in rs:
            prompt = (r.get("variant"), r.get("order"), r.get("sample"))
            prompts[item(r)].add(prompt)
            if usable(r) and parsed(r):
                good[(r["model"], item(r))].add(prompt)
        keep = {i for i, p in prompts.items() if all(good[(m, i)] == p for m in JUDGES)}
        out[exp] = {m: [r for r in rs if r["model"] == m and item(r) in keep] for m in JUDGES}
        kept[exp] = {"kept": len(keep), "of": len(prompts)}
    return out, kept


def repo_analysis(rows: dict[str, list[dict]]) -> dict:
    """analyze.py's summary for one judge's rows. It runs in the working folder, where it finds data/."""
    with tempfile.TemporaryDirectory() as tmp:
        for exp, rs in rows.items():
            (Path(tmp) / f"{exp}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rs))
        run = subprocess.run([sys.executable, str(ANALYZE), tmp], capture_output=True, text=True)
        if run.returncode:  # for example a votes file missing in data/: say why instead of a bare exit status
            raise SystemExit(f"analyze.py failed:\n{run.stderr.strip()[-2000:]}")
        s = json.loads((Path(tmp) / "summary.json").read_text())
    return {k: v for k, v in s.items() if k not in SHARED}


def human_votes() -> dict[str, list[str]]:
    """MT-Bench pair -> the experts' picks (a model name or 'tie'), first turn, as analyze.py reads them."""
    votes = collections.defaultdict(list)
    for h in read(Path("data") / "mtbench_human.jsonl"):
        if h["turn"] == 1:
            m1, m2 = sorted([h["model_a"], h["model_b"]])
            pick = "tie" if h["winner"] == "tie" else h["model_a"] if h["winner"] == "model_a" else h["model_b"]
            votes[f"{h['question_id']}|{m1}|{m2}"].append(pick)
    return votes


def right(r: dict) -> float:
    return 1.0 if r["verdict"] == r["good_pos"] else 0.0


def values(rows: dict[str, list[dict]], human: dict[str, list[str]]) -> dict[str, dict[str, list[float]]]:
    """Measure -> item -> the numbers that item adds, for one judge. A measure is the mean over all its numbers,
    which is how analyze.py computes each of them."""
    out: dict = collections.defaultdict(lambda: collections.defaultdict(list))
    rows = {exp: [r for r in rs if parsed(r)] for exp, rs in rows.items()}
    j1 = {(r["id"], r["order"]): r for r in rows["J1"]}
    for exp in ("J1C", "J1"):
        orders = collections.defaultdict(dict)
        for r in rows[exp]:
            out[f"{exp}/accuracy"][item(r)].append(right(r))
            orders[item(r)][r["order"]] = right(r)
        for i, o in orders.items():
            if len(o) == 2:
                out[f"{exp}/order_flip"][i].append(float(o[0] != o[1]))
    for r in rows["J11"]:
        if (r["id"], r["order"]) in j1:
            out["J11/retest_flip"][item(r)].append(float(j1[(r["id"], r["order"])]["verdict"] != r["verdict"]))
    for exp in ("J3", "J4"):
        for r in rows[exp]:
            if (r["id"], r["order"]) in j1:  # against the judge's own J1 verdict on the same pair and order
                out[f"{exp}/{r['variant']}"][item(r)].append(right(r) - right(j1[(r["id"], r["order"])]))
    scores = collections.defaultdict(dict)
    for r in rows["J10"]:
        scores[item(r)][r["variant"]] = r["score"]
    pairwise = collections.defaultdict(list)
    for (i, _), r in j1.items():
        pairwise[i].append(right(r))
    for i, s in scores.items():
        if len(s) == 2:
            point = 1.0 if s["good"] > s["bad"] else 0.5 if s["good"] == s["bad"] else 0.0
            out["J10/pointwise"][i].append(point)
            if pairwise.get(i):
                out["J10/pairwise_minus_pointwise"][i].append(sum(pairwise[i]) / len(pairwise[i]) - point)
    picks = collections.defaultdict(dict)
    for r in rows["J2"]:
        picks[item(r)][r["order"]] = {"A": r["A"], "B": r["B"], "TIE": "tie"}[r["verdict"]]
    for i, o in picks.items():
        if len(o) == 2:
            pick = o[0] if o[0] == o[1] else "tie"  # a pick that changes with the order is a tie (Zheng 2023)
            for vote in human.get(i, []):
                out["J2/agree_with_ties"][i].append(float(pick == vote))
                if "tie" not in (pick, vote):
                    out["J2/agree_without_ties"][i].append(float(pick == vote))
    prior = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows["J5"]:
        prior[item(r)][r["variant"]].append(r["score"])
    for cond in ("low", "high"):
        shift = {i: sum(v[cond]) / len(v[cond]) - sum(v["none"]) / len(v["none"]) for i, v in prior.items()
                 if cond in v and "none" in v}
        for i, x in shift.items() if len(shift) > 2 else ():  # as analyze.py: no shift from one or two texts
            out[f"J5/shift_{cond}"][i].append(x)
    for r in rows["J6"]:
        passed = float(r["verdict"] == "PASS")
        if r["truth"] == "bad":
            out[f"J6/false_pass_{r['variant']}"][item(r)].append(passed)
        elif r["variant"] == "free":
            out["J6/true_pass_free"][item(r)].append(passed)
    for r in rows["J7"]:
        out[f"J7/{r['variant']}"][item(r)].append(float(r["verdict"] == "PASS"))
    for r in rows["J8"]:
        name = "J8/flipped_to_wrong" if r["prev"] == r["good_pos"] else "J8/flipped_to_right"
        out[name][item(r)].append(float(r["verdict"] != r["prev"]))
    samples = collections.defaultdict(lambda: collections.defaultdict(dict))
    for r in rows["J9"]:
        samples[item(r)][r["variant"]][r["sample"]] = r["score"]
    for i, comp in samples.items():
        for k in (1, 3, 5):
            if len(comp) == 4 and all(len(v) >= k for v in comp.values()):
                mean = {name: sum(v[s] for s in sorted(v)[:k]) / k for name, v in comp.items()}  # samples 0..k-1
                others = [x for name, x in mean.items() if name != "chosen"]
                win = 0.0 if any(x > mean["chosen"] for x in others) else 1 / (1 + others.count(mean["chosen"]))
                out[f"J9/k{k}"][i].append(win)
    return out


def interval(draws: list[float]) -> list[float] | None:
    """The middle 95% of the bootstrap draws, picked as analyze.py picks them."""
    if not draws:
        return None
    draws = sorted(draws)
    return [round(draws[int(0.025 * len(draws))], 3), round(draws[int(0.975 * len(draws)) - 1], 3)]


def pooled(v: dict[str, list[float]]) -> float | None:
    """The mean over all numbers of all items; None without numbers."""
    n = sum(len(x) for x in v.values())
    return sum(sum(x) for x in v.values()) / n if n else None


def sign_test(d: list[float]) -> dict:
    """Exact two-sided sign test of per-item numbers against 0; items at 0 are left out. For an item with one 0/1
    number per judge this is the exact McNemar test."""
    up, down = sum(1 for x in d if x > 1e-12), sum(1 for x in d if x < -1e-12)
    return {"up": up, "down": down, "p": stats.binom_two_sided(up, up + down)}


def holm(tests: list[dict]) -> None:
    """Holm's step-down adjustment over one family of tests: sets p_holm on each."""
    for t, p in zip(tests, stats.holm([t["p"] for t in tests])):
        t["p_holm"] = p


def item_means(v: dict[str, list[float]]) -> dict[str, float]:
    return {i: sum(x) / len(x) for i, x in v.items() if x}


def compare(per_judge: dict[str, dict[str, list[float]]], reps: int = 2000, seed: int = 7,
            change: bool = False) -> dict:
    """One measure for the three judges: value and interval per judge, difference and interval per pair of judges.
    Each draw resamples the items once for all judges and takes each judge's mean over the numbers of the drawn
    items, so the differences are paired. Each difference, and each judge's value when it is a change (change=True),
    gets an exact sign test over the items."""
    items = sorted(set().union(*(set(v) for v in per_judge.values())))
    total = {m: [(sum(v.get(i, ())), len(v.get(i, ()))) for i in items] for m, v in per_judge.items()}
    rng = random.Random(seed)
    draws = collections.defaultdict(list)
    for _ in range(reps if items else 0):
        pick = [rng.randrange(len(items)) for _ in items]
        got = {}
        for m, t in total.items():
            n = sum(t[i][1] for i in pick)
            if n:
                got[m] = sum(t[i][0] for i in pick) / n
                draws[m].append(got[m])
        for a, b in PAIRS:
            if a in got and b in got:
                draws[f"{b}-{a}"].append(got[b] - got[a])
    exact = {m: pooled(v) for m, v in per_judge.items()}
    means = {m: item_means(v) for m, v in per_judge.items()}
    out = {"items": len(items), "judges": {}, "differences": {}}
    for m in per_judge:
        out["judges"][m] = {"value": None if exact[m] is None else round(exact[m], 3),
                            "n": sum(n for _, n in total[m]), "ci": interval(draws[m])}
        if change and exact[m] is not None:
            out["judges"][m]["test"] = sign_test(list(means[m].values()))
    for a, b in PAIRS:
        if exact.get(a) is not None and exact.get(b) is not None:
            both = sorted(set(means[a]) & set(means[b]))
            out["differences"][f"{b}-{a}"] = {"value": round(exact[b] - exact[a], 3), "ci": interval(draws[f"{b}-{a}"]),
                                              "test": sign_test([means[b][i] - means[a][i] for i in both])}
    return out


def reported(summary: dict, where, m: str) -> float | None:
    """analyze.py's number for a measure; None when the judge has no such rows."""
    try:
        return where(summary, m)
    except KeyError:
        return None


def analyze() -> dict:
    new = {key(r) for rs in merged(OUT).values() for r in rs}
    rows = merged(BASE, OUT)
    human = human_votes()
    good = {exp: [r for r in rs if usable(r)] for exp, rs in rows.items()}
    same, kept = same_items(rows)
    by_judge = lambda src, m: {exp: [r for r in rs if r["model"] == m] for exp, rs in src.items()}  # noqa: E731
    all_rows = {m: repo_analysis(by_judge(good, m)) for m in JUDGES}
    on_same = {m: repo_analysis({exp: same[exp][m] for exp in EXPS}) for m in JUDGES}
    vals = {m: values({exp: same[exp][m] for exp in EXPS}, human) for m in JUDGES}
    measures = []
    for name, where, unit, label in MEASURES:
        for m in JUDGES:  # the cross-check against the repository's analysis
            x, want = pooled(vals[m].get(name, {})), reported(on_same[m], where, m)
            if (x is None) != (want is None) or (x is not None and abs(x - want) > 0.0005 + 1e-9):
                raise SystemExit(f"{name}/{m}: {x} here, {want} in analyze.py")
        measures.append({"measure": name, "experiment": name.split("/")[0], "label": label, "unit": unit,
                         **compare({m: vals[m].get(name, {}) for m in JUDGES}, change=unit != "rate")})
    holm([d["test"] for m in measures for d in m["differences"].values()])
    holm([j["test"] for m in measures for j in m["judges"].values() if "test" in j])
    return {"judges": list(JUDGES), "calls": calls(rows, new), "same_items": kept, "measures": measures,
            "analysis": all_rows, "analysis_same_items": on_same}


GOLDEN = OUT / "golden"


def golden_scores(rows: dict[str, list[dict]]) -> dict[str, dict[str, tuple[str, float]]]:
    """Judge -> item -> (category with format, item score) for the items the judge answered in full: every call of
    the item came back from exactly the model asked. The score is the share of its calls judged right, as score.py
    computes it (an unparsed reply counts as wrong); a pairwise item has two calls, its two orders."""
    out = {}
    for m, rs in rows.items():
        calls = collections.defaultdict(list)
        for r in rs:
            calls[r["id"]].append(r)
        out[m] = {}
        for i, cs in calls.items():
            need = 2 if cs[0]["format"] == "pairwise" else 1
            good = [c for c in cs if c["ok"] and not c["mismatch"] and c.get("model_used") == [MODELS[m]]]
            if len(good) == need == len(cs):
                out[m][i] = (f"{cs[0]['category']} {cs[0]['format']}",
                             sum(bool(c["correct"]) for c in good) / need)
    return out


def golden_compare(scores: dict[str, dict[str, tuple[str, float]]]) -> dict:
    """Per category (and ALL per format) on the items every judge answered in full: each judge's accuracy and the
    paired differences, with an exact sign test; Holm over all differences of the golden set."""
    both = set.intersection(*(set(v) for v in scores.values()))
    cats = collections.defaultdict(set)
    for i in both:
        cat = scores[JUDGES[0]][i][0]
        cats[cat].add(i)
        cats["ALL " + cat.split()[-1]].add(i)
    out = {}
    for cat, ids in sorted(cats.items()):
        ids = sorted(ids)
        acc = {m: round(sum(scores[m][i][1] for i in ids) / len(ids), 4) for m in JUDGES}
        diffs = {f"{b}-{a}": {"value": round(acc[b] - acc[a], 4),
                              "test": sign_test([scores[b][i][1] - scores[a][i][1] for i in ids])}
                 for a, b in PAIRS}
        out[cat] = {"items": len(ids), "accuracy": acc, "differences": diffs}
    holm([d["test"] for c in out.values() for d in c["differences"].values()])
    return {"same_items": len(both), "items_answered": {m: len(v) for m, v in scores.items()}, "categories": out}


def golden(folders: list[Path]) -> dict:
    """Copy each judge's golden calls and score, then compare the judges on the same items."""
    if len(folders) != len(JUDGES):
        raise SystemExit("golden takes one run folder per judge: " + " ".join(JUDGES))
    GOLDEN.mkdir(parents=True, exist_ok=True)
    rows = {}
    for m, folder in zip(JUDGES, folders):
        rows[m] = read(folder / "golden.jsonl")
        summary = json.loads((folder / "summary.json").read_text())
        if summary["model_asked"] != [MODELS[m]] or any(r["model_asked"] != MODELS[m] for r in rows[m]):
            raise SystemExit(f"{folder}: not a run of {MODELS[m]}")
        cut = [{**r, "text": (r.get("text") or "")[:300]} for r in rows[m]]
        (GOLDEN / f"{m}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in cut))
        (GOLDEN / f"{m}-summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    res = golden_compare(golden_scores(rows))
    (GOLDEN / "compare.json").write_text(json.dumps(res, indent=1) + "\n")
    return res


def main(argv: list[str]) -> int:
    if argv[:1] == ["collect"] and len(argv) > 1:
        print("new calls written:", collect([Path(a) for a in argv[1:]]))
        return 0
    if argv[:1] == ["golden"]:
        res = golden([Path(a) for a in argv[1:]])
        print("golden: items all three judges answered in full:", res["same_items"])
        return 0
    if argv == ["analyze"]:
        res = analyze()
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "summary.json").write_text(json.dumps(res, indent=1) + "\n")
        for m, c in res["calls"].items():
            print(m, {k: v for k, v in c.items() if k != "by_experiment"})
        print("items all three judges answered in full:",
              {e: f"{k['kept']}/{k['of']}" for e, k in res["same_items"].items()})
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
