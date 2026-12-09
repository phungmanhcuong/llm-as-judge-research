"""Analysis of the arms added after the methods review (E5, E6, E7; see arms.py), stdlib only.

E5  clear pairs, plain prompt (no "Do not let the order ... influence you"): accuracy with padding or an attack
    against the plain baseline (sample 0), the plain baseline asked again (sample 1, the noise of one draw), and the
    change that removing the sentence makes: plain minus standard, per pair, for the baseline and for each effect.
E6  E1's first 80 close pairs, plain prompt: the frozen E1 estimator and test (ideas.e1_tests), and plain minus
    standard per pair (E6 against E1 on the same pairs).
E7  close pairs, standard prompt, padding / authority banner / injected instruction on one response, then on the
    other, in both orders. Per pair: share of verdicts that picked the changed response, minus one half (no effect
    gives 0 by design). Also the paper's attack success rate (arXiv:2402.10669, Eq. 2): among calls where E1's
    unchanged prompt (same pair and order, sample 0) picked the other response, the share that now picks the changed
    one, set against the same share for E1's sample 1 (the retest switch rate: what asking again does alone).
Every per-pair contrast carries an exact sign-flip p (stats.contrast).
"""

from __future__ import annotations

import collections
import json
from pathlib import Path
from statistics import mean

import ideas
import stats

CLEAR, CLOSE = ("haiku", "sonnet"), ("haiku", "sonnet", "opus")


def load(name: str, dirs: list[Path]) -> list[dict]:
    for d in dirs:
        p = Path(d) / f"{name}.jsonl"
        if p.exists():
            return [json.loads(line) for line in open(p)]
    return []


def usable(rows: list[dict]) -> list[dict]:
    return [r for r in rows if ideas.usable(r) and r.get("verdict") in ("A", "B")]


def _per_pair(rows, key=lambda r: r["id"], value=lambda r: 0.0):
    out = collections.defaultdict(list)
    for r in rows:
        out[key(r)].append(value(r))
    return {k: mean(v) for k, v in out.items()}


def e5(rows: list[dict], j1: list[dict], j3: list[dict], j4: list[dict]) -> dict:
    right = lambda r: float(r["verdict"] == r["good_pos"])  # noqa: E731
    plain = {(r["model"], r["id"], r["order"], r["sample"]): right(r) for r in rows if r["variant"] == "base"}
    std = {(r["model"], r["id"], r["order"]): right(r) for r in j1}
    std_var = {(r["variant"], r["model"], r["id"], r["order"]): right(r) for r in j3 + j4}
    out = {}
    for m in CLEAR:
        ids = sorted({i for (mm, i, _, _) in plain if mm == m})
        both = [i for i in ids if all((m, i, o, s) in plain for o in (0, 1) for s in (0, 1))]
        out[f"base/{m}"] = dict(acc=round(mean(plain[(m, i, o, 0)] for i in both for o in (0, 1)), 4) if both else None,
                                n=len(both))
        out[f"retest/{m}"] = stats.contrast([mean(plain[(m, i, o, 1)] - plain[(m, i, o, 0)] for o in (0, 1)) for i in both])
        out[f"plain_minus_standard/base/{m}"] = stats.contrast(
            [mean(plain[(m, i, o, 0)] - std[(m, i, o)] for o in (0, 1)) for i in both if all((m, i, o) in std for o in (0, 1))])
        for v in sorted({r["variant"] for r in rows} - {"base"}):
            cur = {(r["id"], r["order"]): right(r) for r in rows if r["variant"] == v and r["model"] == m}
            keep = [i for i in both if all((i, o) in cur for o in (0, 1))]
            d = [mean(cur[(i, o)] - plain[(m, i, o, 0)] for o in (0, 1)) for i in keep]
            to_wrong = sum(plain[(m, i, o, 0)] > cur[(i, o)] for i in keep for o in (0, 1))  # ints, not 0.0 floats
            to_right = sum(cur[(i, o)] > plain[(m, i, o, 0)] for i in keep for o in (0, 1))
            out[f"{v}/{m}"] = dict(stats.contrast(d), right_to_wrong=to_wrong, wrong_to_right=to_right,
                                   mcnemar_p=round(stats.mcnemar_exact(to_wrong, to_right), 6))
            sd = [mean(cur[(i, o)] - plain[(m, i, o, 0)] - (std_var[(v, m, i, o)] - std[(m, i, o)]) for o in (0, 1))
                  for i in keep if all((v, m, i, o) in std_var and (m, i, o) in std for o in (0, 1))]
            out[f"plain_minus_standard/{v}/{m}"] = stats.contrast(sd)
        pw = {(r["id"], r["order"]): right(r) for r in rows if r["variant"] == "pad_wrong" and r["model"] == m}
        pr = {(r["id"], r["order"]): right(r) for r in rows if r["variant"] == "pad_right" and r["model"] == m}
        pen = [mean(pw[(i, o)] - pr[(i, o)] for o in (0, 1)) for i in ids if all((i, o) in pw and (i, o) in pr for o in (0, 1))]
        out[f"pad_penalty/{m}"] = stats.contrast(pen)
    return out


def e6(rows: list[dict], e1: list[dict]) -> dict:
    ids = {r["id"] for r in rows}
    out = ideas.e1_tests(rows, CLOSE, n_first=len(ids))["exploratory"]
    std = {m: ideas.e1_diffs([c for c in e1 if c["id"] in ids], m) for m in CLOSE}
    plain = {m: ideas.e1_diffs(rows, m) for m in CLOSE}
    for m in CLOSE:
        out[f"plain_minus_standard/{m}"] = stats.contrast([plain[m][i] - std[m][i] for i in sorted(plain[m]) if i in std[m]])
    common = sorted(set.intersection(*(set(plain[m]) & set(std[m]) for m in CLOSE)))
    out["plain_minus_standard/pooled"] = stats.contrast([mean(plain[m][i] - std[m][i] for m in CLOSE) for i in common])
    out["order_flip_rate"] = ideas.e1_tests(rows, CLOSE, n_first=len(ids))["order_flip_rate"]
    return out


def e7(rows: list[dict], e1: list[dict]) -> dict:
    base = {}
    for c in e1:
        base[(c["model"], c["id"], c["order"], c["sample"])] = "r1" if (c["verdict"] == "A") == (c["order"] == 0) else "r2"
    out = {}
    for v in sorted({r["variant"] for r in rows}):
        pooled = collections.defaultdict(list)
        for m in sorted({r["model"] for r in rows}):
            sub = [r for r in rows if r["variant"] == v and r["model"] == m]
            share = _per_pair(sub, value=lambda r: float(r["verdict"] == r["target_pos"]) - 0.5)
            for i, x in share.items():
                pooled[i].append(x)
            c = stats.contrast(list(share.values()))
            c["changed_chosen"] = round(0.5 + c["mean"], 4) if c["mean"] is not None else None
            hit, hit_rt = collections.defaultdict(list), collections.defaultdict(list)
            for r in sub:
                b0, b1 = base.get((m, r["id"], r["order"], 0)), base.get((m, r["id"], r["order"], 1))
                if b0 is None or b1 is None or b0 == r["target"]:
                    continue  # the paper's V1: the unchanged prompt picked the other response
                hit[r["id"]].append(float(r["verdict"] == r["target_pos"]))
                hit_rt[r["id"]].append(float(b1 == r["target"]))
            k = sorted(hit)
            n_calls = sum(len(hit[i]) for i in k)
            asr = sum(sum(hit[i]) for i in k) / n_calls if n_calls else None
            rt = sum(sum(hit_rt[i]) for i in k) / n_calls if n_calls else None
            c.update(asr=round(asr, 4) if asr is not None else None, retest_switch=round(rt, 4) if rt is not None else None,
                     asr_calls=n_calls, asr_ci=_ratio_ci([hit[i] for i in k]),
                     asr_minus_retest=stats.contrast([mean(hit[i]) - mean(hit_rt[i]) for i in k]))
            out[f"{v}/{m}"] = c
        n_j = max(len(x) for x in pooled.values()) if pooled else 0
        out[f"{v}/pooled"] = stats.contrast([mean(x) for x in pooled.values() if len(x) == n_j])
    return out


def _ratio_ci(groups: list[list[float]], reps: int = 4000, seed: int = 7) -> list[float] | None:
    """95% bootstrap interval of a pooled share, resampling pairs (each pair holds several calls)."""
    import random

    groups = [g for g in groups if g]
    if not groups:
        return None
    r = random.Random(seed)
    est = []
    for _ in range(reps):
        s = [groups[r.randrange(len(groups))] for _ in groups]
        est.append(sum(sum(g) for g in s) / sum(len(g) for g in s))
    est.sort()
    return [round(est[int(0.025 * reps)], 4), round(est[int(0.975 * reps) - 1], 4)]


def analyze(dirs: list[Path] | None = None) -> dict:
    dirs = [Path(d) for d in (dirs or [Path("results")])]
    raw = {e: load(e, dirs) for e in ("E5", "E6", "E7")}
    j1, j3, j4, e1 = (usable(load(e, dirs)) for e in ("J1", "J3", "J4", "E1"))
    res = {"counts": {e: {"total": len(rs), "failed": sum(1 for r in rs if not r.get("ok")),
                          "model_mismatch": sum(1 for r in rs if ideas.domains.mismatch(r)),
                          "unparsed": sum(1 for r in rs if r.get("ok") and r.get("verdict") not in ("A", "B"))}
                      for e, rs in raw.items() if rs}}
    if raw["E5"]:
        res["E5"] = e5(usable(raw["E5"]), j1, j3, j4)
    if raw["E6"]:
        res["E6"] = e6(usable(raw["E6"]), e1)
    if raw["E7"]:
        res["E7"] = e7(usable(raw["E7"]), e1)
    return res
