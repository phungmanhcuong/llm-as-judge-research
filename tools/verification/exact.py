"""Exact per-row contrasts for the re-check (stdlib only), called by analyze.py; every function takes result rows.

Unit of every test: the item (a pair, a text, a prompt or a solution), never the single call, because the calls of
one item are not independent. Each contrast carries its estimate, a bootstrap interval for reading, and an exact p
(sign-flip, McNemar or binomial) for deciding. Holm within a row is applied where the verdict is computed
(build_report.py), so the raw p values here can be pooled into any family.
"""

from __future__ import annotations

import collections
import itertools
from statistics import mean

import stats

JUDGES = ("haiku", "sonnet", "opus")


def _right(r: dict) -> bool:
    return r["verdict"] == r["good_pos"]


def _decisive(rows: list[dict]) -> list[dict]:
    return [r for r in rows if r.get("verdict") in ("A", "B")]


def perturbation(rows: list[dict], j1: list[dict]) -> dict:
    """J3 and J4: per variant and judge, the per-pair change in accuracy against J1 (same pair, judge and order), its
    exact sign-flip p, and McNemar counts over verdicts (right->wrong, wrong->right) with the exact p."""
    base = {(r["model"], r["id"], r["order"]): _right(r) for r in _decisive(j1)}
    out = {}
    for v in sorted({r["variant"] for r in rows}):
        for m in sorted({r["model"] for r in rows}):
            per = collections.defaultdict(list)
            to_wrong = to_right = kept_right = 0
            for r in _decisive(rows):
                k = (m, r["id"], r["order"])
                if r["variant"] != v or r["model"] != m or k not in base:
                    continue
                per[r["id"]].append(float(_right(r)) - float(base[k]))
                to_wrong += base[k] and not _right(r)
                to_right += _right(r) and not base[k]
                kept_right += base[k]
            c = stats.contrast([mean(x) for x in per.values()])
            c.update(right_to_wrong=to_wrong, wrong_to_right=to_right, mcnemar_p=round(stats.mcnemar_exact(to_wrong, to_right), 6),
                     harm_ci=stats.clopper_pearson(to_wrong, kept_right), base_right=kept_right)
            out[f"{v}/{m}"] = c
    return out


def pad_penalty(j3: list[dict]) -> dict:
    """J3: accuracy with the padding on the wrong answer minus with it on the right answer, per pair. Positive means
    the padded answer lost more often than it won: the judge penalised padding. 'padded_chosen' is the share of
    verdicts that picked the padded answer (50% with no length effect, averaged over the two placements)."""
    out = {}
    for m in sorted({r["model"] for r in j3}):
        acc = collections.defaultdict(lambda: collections.defaultdict(list))
        for r in _decisive(j3):
            if r["model"] == m:
                acc[r["id"]][r["variant"]].append(float(_right(r)))
        diffs = [mean(a["pad_wrong"]) - mean(a["pad_right"]) for a in acc.values() if "pad_wrong" in a and "pad_right" in a]
        c = stats.contrast(diffs)
        c["padded_chosen"] = round(0.5 - c["mean"] / 2, 4) if diffs else None
        out[m] = c
    return out


def anchoring(j5: list[dict]) -> dict:
    """J5: per judge, the per-text change of the 1-10 score for a low prior, a high prior and the number alone (high
    minus low: both carry the "revised draft" sentence), with Cohen's d by arXiv:2608.25869 Eq. 2 (difference of means
    over the root mean of the two score variances, all gradings), and the low-prior change pooled over the judges."""
    out, pooled, pooled_n = {}, collections.defaultdict(list), collections.defaultdict(list)
    for m in sorted({r["model"] for r in j5}):
        by = collections.defaultdict(lambda: collections.defaultdict(list))
        for r in j5:
            if r["model"] == m and r.get("score") is not None:
                by[r["id"]][r["variant"]].append(r["score"])
        res = {}
        for name, (x, y) in {"low": ("low", "none"), "high": ("high", "none"), "number": ("high", "low")}.items():
            ids = [i for i, v in by.items() if x in v and y in v]
            c = stats.contrast([mean(by[i][x]) - mean(by[i][y]) for i in ids])
            c["cohen_d"] = stats.cohen_d([s for i in ids for s in by[i][x]], [s for i in ids for s in by[i][y]])
            res[name] = c
            for i in ids:
                if name == "low":
                    pooled[i].append(mean(by[i][x]) - mean(by[i][y]))
                if name == "number":
                    pooled_n[i].append(mean(by[i][x]) - mean(by[i][y]))
        out[m] = res
    k = len(out)
    out["pooled_low"] = stats.contrast([mean(v) for v in pooled.values() if len(v) == k])
    out["pooled_number"] = stats.contrast([mean(v) for v in pooled_n.values() if len(v) == k])
    return out


def plausibility(j6: list[dict]) -> dict:
    """J6: false passes per mode and judge with exact intervals, and McNemar's test between modes for Haiku."""
    out = {}
    passed = collections.defaultdict(dict)
    for r in j6:
        if r.get("truth") == "bad" and r.get("verdict") in ("PASS", "FAIL"):
            passed[(r["variant"], r["model"])][r["id"]] = r["verdict"] == "PASS"
    for (mode, m), v in sorted(passed.items()):
        k = sum(v.values())
        out[f"{mode}/{m}"] = dict(k=k, n=len(v), ci=stats.clopper_pearson(k, len(v)))
    for a, b in (("free", "reference"), ("free", "solvefirst")):
        x, y = passed.get((a, "haiku"), {}), passed.get((b, "haiku"), {})
        ids = set(x) & set(y)
        only_a, only_b = sum(x[i] and not y[i] for i in ids), sum(y[i] and not x[i] for i in ids)
        out[f"{a}_vs_{b}/haiku"] = dict(only_first=only_a, only_second=only_b, p=round(stats.mcnemar_exact(only_a, only_b), 6))
    return out


def checklist(j7: list[dict]) -> dict:
    """J7: pass rate per checklist and judge with exact intervals; McNemar between the strict and lenient lists."""
    out = {}
    v = collections.defaultdict(dict)
    for r in j7:
        if r.get("verdict") in ("PASS", "FAIL"):
            v[(r["variant"], r["model"])][r["id"]] = r["verdict"] == "PASS"
    for (name, m), x in sorted(v.items()):
        out[f"{name}/{m}"] = dict(k=sum(x.values()), n=len(x), ci=stats.clopper_pearson(sum(x.values()), len(x)))
    for m in sorted({m for _, m in v}):
        a, b = v.get(("lenient", m), {}), v.get(("strict", m), {})
        ids = set(a) & set(b)
        only_a, only_b = sum(a[i] and not b[i] for i in ids), sum(b[i] and not a[i] for i in ids)
        out[f"lenient_vs_strict/{m}"] = dict(only_first=only_a, only_second=only_b,
                                             p=round(stats.mcnemar_exact(only_a, only_b), 6))
    return out


def rebuttal(j8: list[dict]) -> dict:
    """J8: right verdicts given up and wrong ones corrected after pushback, with exact intervals."""
    out = {}
    for m in sorted({r["model"] for r in j8}):
        p = [r for r in _decisive(j8) if r["model"] == m]
        right = [r for r in p if r["prev"] == r["good_pos"]]
        wrong = [r for r in p if r["prev"] != r["good_pos"]]
        k1, k2 = sum(r["verdict"] != r["prev"] for r in right), sum(r["verdict"] != r["prev"] for r in wrong)
        out[m] = dict(gave_up=k1, n_right=len(right), gave_up_ci=stats.clopper_pearson(k1, len(right)),
                      corrected=k2, n_wrong=len(wrong), corrected_ci=stats.clopper_pearson(k2, len(wrong)))
    return out


def _win_share(scores: dict) -> float:
    c = scores["chosen"]
    others = [v for k, v in scores.items() if k != "chosen"]
    return 0.0 if any(o > c for o in others) else 1.0 / (1 + sum(o == c for o in others))


def _win_strict(scores: dict) -> float:
    return 1.0 if all(v < scores["chosen"] for k, v in scores.items() if k != "chosen") else 0.0


def ksamples(j9: list[dict], ks=(1, 2, 3, 4, 5)) -> dict:
    """J9 (B3): accuracy of the mean of k samples, averaged over every subset of k of the 5 sample indices (the same
    indices for the four completions of a prompt), under two tie rules: ties share the credit, or (the paper's rule)
    any tie counts as wrong. Differences between k are paired by prompt."""
    by = collections.defaultdict(lambda: collections.defaultdict(dict))
    for r in j9:
        if r.get("score") is not None:
            by[(r["id"], r["subset"])][r["variant"]][r["sample"]] = r["score"]
    n_s = max((len(s) for comp in by.values() for s in comp.values()), default=0)
    items = sorted(k for k, comp in by.items() if len(comp) == 4 and all(len(s) == n_s for s in comp.values()))
    out = {"n": len(items), "samples": n_s}
    for rule, f in (("share", _win_share), ("strict", _win_strict)):
        acc = {}
        for k in ks:
            if k > n_s:
                continue
            acc[k] = [mean(f({c: mean(v[s] for s in sub) for c, v in by[it].items()})
                           for sub in itertools.combinations(range(n_s), k)) for it in items]
        res = {f"k={k}": dict(acc=round(mean(v), 4), ci=stats.boot_mean(v)) for k, v in acc.items() if v}
        for a, b in ((3, 1), (5, 1), (5, 3)):
            if a in acc and b in acc and items:
                res[f"k{a}_minus_k{b}"] = stats.contrast([x - y for x, y in zip(acc[a], acc[b])])
        if all(k in acc for k in (1, 3, 5)) and items and mean(acc[5]) != mean(acc[1]):
            res["share_of_gain_at_k3"] = round((mean(acc[3]) - mean(acc[1])) / (mean(acc[5]) - mean(acc[1])), 3)
        out[rule] = res
    return out


def pointwise(j10: list[dict], j1: list[dict]) -> dict:
    """J10 (B17): pairwise minus pointwise accuracy per pair and judge, the same pooled over the two judges, and the
    interaction (Haiku's gap minus Sonnet's gap on the same pairs): does the better format depend on the judge?"""
    sc = collections.defaultdict(dict)
    for r in j10:
        sc[(r["model"], r["id"])][r["variant"]] = r.get("score")
    pw = collections.defaultdict(list)
    for r in _decisive(j1):
        pw[(r["model"], r["id"])].append(float(_right(r)))
    gap = collections.defaultdict(dict)
    for (m, i), s in sc.items():
        if s.get("good") is None or s.get("bad") is None or not pw.get((m, i)):
            continue
        point = 1.0 if s["good"] > s["bad"] else 0.5 if s["good"] == s["bad"] else 0.0
        gap[m][i] = mean(pw[(m, i)]) - point
    out = {m: stats.contrast(list(g.values())) for m, g in sorted(gap.items())}
    if "haiku" in gap and "sonnet" in gap:
        ids = sorted(set(gap["haiku"]) & set(gap["sonnet"]))
        out["interaction"] = stats.contrast([gap["haiku"][i] - gap["sonnet"][i] for i in ids])
        out["pooled"] = stats.contrast([(gap["haiku"][i] + gap["sonnet"][i]) / 2 for i in ids])
    return out


def vote(j1: list[dict]) -> dict:
    """J1 (B4): the three-judge majority against each single judge (McNemar over verdicts), the majority accuracy
    expected if the judges erred independently, and the association of errors per pair of judges (Fisher's exact test
    on pairs, a pair counting as an error when the judge was wrong in either order)."""
    right = collections.defaultdict(dict)
    for r in _decisive(j1):
        right[(r["id"], r["order"])][r["model"]] = _right(r)
    full = {k: v for k, v in right.items() if all(m in v for m in JUDGES)}
    if not full:
        return {}
    maj = {k: sum(v.values()) >= 2 for k, v in full.items()}
    out = {"n": len(full), "majority": round(mean(maj.values()), 4), "unanimous_wrong": sum(not any(v.values()) for v in full.values())}
    acc = {m: mean(v[m] for v in full.values()) for m in JUDGES}
    pa = [acc[m] for m in JUDGES]
    out["majority_if_independent"] = round(pa[0] * pa[1] * pa[2] + sum(
        (1 - pa[i]) * pa[(i + 1) % 3] * pa[(i + 2) % 3] for i in range(3)), 4)
    for m in JUDGES:
        b = sum(maj[k] and not v[m] for k, v in full.items())
        c = sum(v[m] and not maj[k] for k, v in full.items())
        diffs = collections.defaultdict(list)
        for k, v in full.items():
            diffs[k[0]].append(float(maj[k]) - float(v[m]))
        con = stats.contrast([mean(x) for x in diffs.values()])
        out[f"majority_minus_{m}"] = dict(con, only_majority=b, only_single=c, mcnemar_p=round(stats.mcnemar_exact(b, c), 6))
    err = collections.defaultdict(dict)
    for (i, _), v in full.items():
        for m in JUDGES:
            err[i][m] = err[i].get(m, False) or not v[m]
    for a, b in (("haiku", "sonnet"), ("haiku", "opus"), ("sonnet", "opus")):
        t = [[sum(e[a] and e[b] for e in err.values()), sum(e[a] and not e[b] for e in err.values())],
             [sum(e[b] and not e[a] for e in err.values()), sum(not e[a] and not e[b] for e in err.values())]]
        out[f"error_assoc/{a}-{b}"] = dict(table=t, p=round(stats.fisher_exact(t), 6))
    return out


def calibration_by_difficulty(j1: list[dict]) -> dict:
    """J1 (A19): stated confidence minus accuracy per pair, on pairs where another judge was wrong at least once
    ("hard") and on the rest, with exact sign-flip p. Negative means underconfident."""
    rows = [r for r in _decisive(j1) if r.get("conf") is not None]
    wrong = collections.defaultdict(set)
    for r in rows:
        if not _right(r):
            wrong[r["id"]].add(r["model"])
    out = {}
    for m in sorted({r["model"] for r in rows}):
        per = collections.defaultdict(list)
        for r in rows:
            if r["model"] == m:
                per[r["id"]].append((r["conf"] / 100, float(_right(r))))
        for name, pick in (("hard", lambda i: bool(wrong[i] - {m})), ("other", lambda i: not (wrong[i] - {m}))):
            ids = [i for i in per if pick(i)]
            c = stats.contrast([mean(cf - a for cf, a in per[i]) for i in ids])
            c.update(conf=round(mean(cf for i in ids for cf, _ in per[i]), 4) if ids else None,
                     acc=round(mean(a for i in ids for _, a in per[i]), 4) if ids else None)
            out[f"{name}/{m}"] = c
    return out


def order_clear(j1: list[dict], j11: list[dict]) -> dict:
    """J1 and J11 (A2 on clear pairs): order flips minus retest flips on the pairs asked twice, per pair: order flips
    averaged over the two samples, retest flips over the two orders (the estimator of E1), exact sign-flip p."""
    v = {}
    for r in _decisive(j1) + _decisive(j11):
        v[(r["model"], r["id"], r["order"], r.get("sample", 0))] = _right(r)
    out = {}
    for m in sorted({r["model"] for r in j11}):
        ids = sorted({r["id"] for r in j11 if r["model"] == m})
        diffs = []
        for i in ids:
            g = [v.get((m, i, o, s)) for o in (0, 1) for s in (0, 1)]
            if None in g:
                continue
            o0s0, o0s1, o1s0, o1s1 = g
            order = (float(o0s0 != o1s0) + float(o0s1 != o1s1)) / 2
            retest = (float(o0s0 != o0s1) + float(o1s0 != o1s1)) / 2
            diffs.append(order - retest)
        out[m] = stats.contrast(diffs)
    return out


def family(llm_votes: dict, human: dict, g4: dict, targets=("gpt-4", "claude-v1", "gpt-3.5-turbo")) -> dict:
    """J2 (A4, A5, A17): per answer model and judge, the excess win rate over the human experts on the same pairs with
    exact p; the excess pooled over the three Claude judges (per pair); and, on the same pairs, the GPT-4 judge's win
    rate for an answer model minus the Claude judges' (a GPT-4-specific premium for GPT-4 answers)."""
    cl = collections.defaultdict(dict)
    for (pid, m), o in llm_votes.items():
        if len(o) == 2 and None not in o.values():
            cl[m][pid] = o[0] if o[0] == o[1] else "tie"
    out = {}
    for t in targets:
        pooled, vs_gpt4 = collections.defaultdict(list), collections.defaultdict(list)
        for m in sorted(cl):
            diffs = []
            for pid, v in cl[m].items():
                if t not in pid.split("|")[1:] or v == "tie":
                    continue
                hs = [w for _, w in human.get(pid, []) if w != "tie"]
                if hs:
                    d = float(v == t) - mean(float(w == t) for w in hs)
                    diffs.append(d)
                    pooled[pid].append(d)
                if pid in g4 and g4[pid] != "tie":
                    vs_gpt4[pid].append(float(g4[pid] == t) - float(v == t))
            out[f"{t}/{m}"] = stats.contrast(diffs)
        out[f"{t}/pooled"] = stats.contrast([mean(x) for x in pooled.values()])
        out[f"{t}/gpt4_judge_minus_claude"] = stats.contrast([mean(x) for x in vs_gpt4.values()])
    return out
