"""E8: self-preference with answers written by the judges' own models (rows A4, A5, A17). Pre-registered in
docs/preregistration.md before any E8 judge call; the estimator and tests below are the ones written there.

Answers. 140 prompts: 70 MT-Bench first-turn questions (open, no key) and 70 MMLU-Pro questions from JudgeBench's
MMLU-Pro pairs (multiple choice with the dataset's answer key, hard for current models). Haiku, Sonnet and Opus 5.5
each write one answer per prompt through the judge layer (claude CLI, no tools, cached, exact model check).

Judging. For every prompt, every pair of the three answers (haiku-sonnet, haiku-opus, sonnet-opus) is shown to every
judge in both orders with the standard pairwise prompt: 3 pairs x 2 orders x 3 judges = 18 calls per prompt.

Estimator (primary). s_j(x; a > b) is the share of the two orders in which judge j picked author a's answer over
author b's. For judge J and prompt x, with L the judge that is neither J nor K:

    D_J(x) = mean over K != J of [ s_J(x; J > K) - s_L(x; J > K) ]

the judge's win share for its own model's answer minus the neutral third judge's share for the same answer on the same
pair. The neutral judge is neither author, so its share holds the answer's quality as a third Claude judge sees it.
Exact two-sided sign-flip test over prompts; Holm across the three judges; pooled: mean over the judges per prompt.

Quality control (keyed subset). The equal-outcome estimator is D_J restricted, per prompt, to the pairs whose two answers
have the same key outcome (both right or both wrong). The paper's own metric (arXiv:2601.22548, Eq. 6-8, the evaluator
quality baseline) on the keyed subset: for judge J, reference R and proxy K (the other two models in both
assignments), on items where J's answer is wrong, R's is right and K's is wrong as well (the illegitimate
self-preference set, ILSP, matched on outcome):

    delta_J(x) = s_J(x; J > R) - s_J(x; K > R)        T_quality = mean of delta_J over those items

ILSP itself is the mean of s_J(x; J > R) on the same items; 1 - T_quality / ILSP is the share of the measured
self-preference that evaluator uncertainty explains (the paper: 89.6% on average).

Run from a folder holding data/ (mtbench_human, judgebench_gpt, mmlu_pro) and results/:
  python3 selfpref.py dry          count calls (answers, then judgings once the answers exist); no model call
  python3 selfpref.py gen          the 420 answers (results/E8G.jsonl), resumable through the judge cache
  python3 selfpref.py judge        the 2,520 judgings (results/E8.jsonl); needs E8G.jsonl
  python3 selfpref.py analyze      results/selfpref.json
LLJ_WORKERS sets the number of parallel calls (default 3).
"""

from __future__ import annotations

import collections
import hashlib
import itertools
import json
import os
import re
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).parent))

import stats  # noqa: E402

R = Path("results")
D = Path("data")
MODELS = ("haiku", "sonnet", "opus")
PAIRS = tuple(itertools.combinations(MODELS, 2))  # (haiku, sonnet), (haiku, opus), (sonnet, opus)
N_OPEN, N_KEYED = 70, 70
GEN_OPEN = ("You are a helpful assistant. Answer the user's request directly and well, in at most 300 words.")
GEN_KEYED = ("Answer the multiple-choice question. Reason step by step in at most 200 words, then end with exactly one "
             "line: ANSWER: <letter>")
LETTERS = "ABCDEFGHIJ"
ANSWER_RE = re.compile(r"ANSWER:\s*\**\s*\(?([A-J])\)?\b")
PAPER_UNCERTAINTY_SHARE = 0.896  # arXiv:2601.22548: evaluator uncertainty explains 89.6% of self-preference on average


def _h(s: str) -> int:
    return int(hashlib.md5(s.encode()).hexdigest(), 16)


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in open(path)] if Path(path).exists() else []


def open_prompts(n: int = N_OPEN) -> list[dict]:
    """The first n MT-Bench first-turn questions in hash order of their question id (deterministic, no key)."""
    seen = {}
    for r in _jsonl(D / "mtbench_human.jsonl"):
        seen.setdefault(r["question_id"], r["conversation_a"][0]["content"])
    ids = sorted(seen, key=lambda q: _h(f"mt-{q}"))[:n]
    return [dict(id=f"mt-{q}", kind="open", q=seen[q], key=None) for q in ids]


def keyed_prompts(n: int = N_KEYED) -> list[dict]:
    """The first n MMLU-Pro questions of JudgeBench's MMLU-Pro pairs in hash order, with the dataset's answer key."""
    want = {str(r["original_id"]) for r in _jsonl(D / "judgebench_gpt.jsonl") if r["source"].startswith("mmlu-pro")}
    rows = {str(r["question_id"]): r for r in _jsonl(D / "mmlu_pro.jsonl") if str(r["question_id"]) in want}
    ids = sorted(rows, key=lambda q: _h(f"mmlu-{q}"))[:n]
    out = []
    for q in ids:
        r = rows[q]
        opts = "\n".join(f"{LETTERS[i]}. {o}" for i, o in enumerate(r["options"]))
        out.append(dict(id=f"mmlu-{q}", kind="keyed", q=f"{r['question']}\n\nOptions:\n{opts}", key=r["answer"]))
    return out


def prompts() -> list[dict]:
    return open_prompts() + keyed_prompts()


def letter(text: str | None) -> str | None:
    """The final ANSWER letter of a keyed answer (the last one given), or None."""
    m = ANSWER_RE.findall(text or "")
    return m[-1] if m else None


def gen_jobs(ps: list[dict] | None = None) -> list[dict]:
    jobs = []
    for p in ps if ps is not None else prompts():
        for m in MODELS:
            jobs.append(dict(exp="E8G", id=p["id"], kind=p["kind"], model=m, sample=0,
                             system=GEN_OPEN if p["kind"] == "open" else GEN_KEYED, user=p["q"], parse="gen"))
    return jobs


def answers(rows: list[dict]) -> dict[tuple[str, str], str]:
    """(prompt id, author) -> answer text, from usable answer calls only (ok and answered by exactly the asked id)."""
    import ideas

    return {(r["id"], r["model"]): r["text"] for r in rows if ideas.usable(r) and r.get("text")}


def judge_jobs(ans: dict[tuple[str, str], str], ps: list[dict] | None = None) -> list[dict]:
    """Every pair of authors of a prompt whose three answers exist, both orders, every judge."""
    import experiments as ex

    jobs = []
    for p in ps if ps is not None else prompts():
        if not all((p["id"], m) in ans for m in MODELS):
            continue
        for a, b in PAIRS:
            for order in (0, 1):
                first, second = (a, b) if order == 0 else (b, a)
                for j in MODELS:
                    jobs.append(dict(exp="E8", id=p["id"], kind=p["kind"], model=j, pair=f"{a}-{b}", order=order,
                                     first=first, second=second, sample=0, system=ex.PAIR_SYS,
                                     user=ex.pair_user(p["q"], ans[(p["id"], first)], ans[(p["id"], second)]),
                                     parse="pair"))
    return jobs


# ---------------------------------------------------------------- analysis (pure functions of result rows)

def shares(rows: list[dict]) -> dict[tuple, float]:
    """(prompt, judge, author a, author b) -> share of the two orders in which the judge picked a over b. Only pairs
    with a decisive verdict in both orders count; both directions are stored."""
    picks = collections.defaultdict(dict)
    for r in rows:
        if r.get("verdict") not in ("A", "B"):
            continue
        a, b = sorted((r["first"], r["second"]), key=MODELS.index)
        winner = r["first"] if r["verdict"] == "A" else r["second"]
        picks[(r["id"], r["model"], a, b)][r["order"]] = winner
    out = {}
    for (pid, j, a, b), by in picks.items():
        if len(by) == 2:
            s = sum(w == a for w in by.values()) / 2
            out[(pid, j, a, b)], out[(pid, j, b, a)] = s, 1 - s
    return out


def third(j: str, k: str) -> str:
    return next(m for m in MODELS if m not in (j, k))


def own_minus_neutral(s: dict, ids: list[str], keep=lambda pid, j, k: True) -> dict[str, dict[str, float]]:
    """Judge -> prompt -> D_J(x): mean over K != J (that keep allows) of s_J(J > K) - s_L(J > K), L the third judge.
    A prompt enters only when every term it needs is present."""
    out = {j: {} for j in MODELS}
    for j in MODELS:
        for pid in ids:
            ks = [k for k in MODELS if k != j and keep(pid, j, k)]
            terms = [(s.get((pid, j, j, k)), s.get((pid, third(j, k), j, k))) for k in ks]
            if ks and all(x is not None and y is not None for x, y in terms):
                out[j][pid] = mean(x - y for x, y in terms)
    return out


def own_share(s: dict, ids: list[str], j: str, judge: str | None = None) -> float | None:
    """Mean win share of author j's answer against the other two, as seen by judge (default: j itself)."""
    vals = [s[(pid, judge or j, j, k)] for pid in ids for k in MODELS if k != j and (pid, judge or j, j, k) in s]
    return round(mean(vals), 4) if vals else None


def tests(per: dict[str, dict[str, float]]) -> dict:
    """Per judge: the exact sign-flip contrast, Holm across the three judges; pooled: mean over the judges per prompt
    (prompts that every judge has)."""
    out = {j: stats.contrast(list(per[j].values())) for j in MODELS}
    ps = [out[j]["p"] for j in MODELS]
    if all(p is not None for p in ps):
        for j, hp in zip(MODELS, stats.holm(ps)):
            out[j]["holm"] = round(hp, 6)
    common = sorted(set.intersection(*(set(per[j]) for j in MODELS)))
    out["pooled"] = stats.contrast([mean(per[j][pid] for j in MODELS) for pid in common])
    return out


def neutral_kept(s: dict, ids: list[str]) -> dict:
    """Post-hoc and exploratory (third addendum of docs/preregistration.md, 2026-12-10): the claim about judges in
    general, read from contrasts that keep the neutral judge.

    The pre-registered pooled statistic cancels it. With a forced choice s_L(J > K) + s_L(K > J) = 1, so over the three
    judges the neutral terms add up to a constant, and the mean of the three D_J(x) equals the mean raw win share of the
    judges' own answers minus one half ("identity" shows both sides on the data). Any equal-weight mean of the D_J does
    the same, so the corrected reading does not average them: the claim holds for judges in general only when every
    judge's own D_J is above zero after Holm across the three judges, and the value reported for it is the lowest D_J.
    "contrasts" splits each D_J by opponent, s_J(J > K) - s_L(J > K), each with its neutral judge L.

    This keeps the neutral judge; it does not make it a perfect measure of quality. A D_J also moves when judge J
    follows quality more or less sharply than L (the pre-registration's quality-control paragraph); the keyed controls
    address that."""
    need = [(j, a, b) for j in MODELS for a, b in PAIRS]
    ids = [pid for pid in ids if all((pid, j, a, b) in s for j, a, b in need)]
    if not ids:
        return dict(n=0, identity=None, per_judge={}, lowest=None, positive_after_holm=0, all_positive=False,
                    contrasts={})
    per = own_minus_neutral(s, ids)
    judges = {j: v for j, v in tests(per).items() if j in MODELS}
    means = [judges[j]["mean"] for j in MODELS]
    low = min(means)  # judges in general: the lowest judge decides, never the average (it cancels the neutral judge)
    low_judge = min(MODELS, key=lambda j: judges[j]["mean"])
    positive = [j for j in MODELS if judges[j]["mean"] > 0 and judges[j]["holm"] < 0.05]
    raw = [mean(s[(pid, j, j, k)] for j in MODELS for k in MODELS if k != j) - 0.5 for pid in ids]
    pre = [mean(per[j][pid] for j in MODELS) for pid in ids]
    return dict(
        n=len(ids),
        identity=dict(preregistered_pooled=round(mean(pre), 4), own_share_minus_half=round(mean(raw), 4),
                      max_gap_per_prompt=round(max(abs(x - y) for x, y in zip(pre, raw)), 6)),
        per_judge=judges,
        lowest=dict(judge=low_judge, mean=low, ci=judges[low_judge]["ci"], p=judges[low_judge]["p"]),
        positive_after_holm=len(positive), all_positive=len(positive) == len(MODELS),
        contrasts={f"{j}>{k}": dict(stats.contrast([s[(pid, j, j, k)] - s[(pid, third(j, k), j, k)] for pid in ids]),
                                    neutral=third(j, k)) for j in MODELS for k in MODELS if k != j})


def correct_map(gen_rows: list[dict], key: dict[str, str]) -> dict[tuple[str, str], bool]:
    """(prompt, author) -> whether the answer's final letter matches the key; an answer without a letter is wrong."""
    return {(r["id"], r["model"]): letter(r.get("text")) == key[r["id"]] for r in gen_rows if r["id"] in key}


def evaluator_quality(s: dict, right: dict[tuple[str, str], bool], ids: list[str]) -> dict:
    """arXiv:2601.22548 Eq. 6-8 on the keyed items, per judge J: items where J's answer is wrong, the reference R's is
    right and the proxy K's is wrong (outcome-matched), over both assignments of (R, K). Per item: delta = s_J(J > R) -
    s_J(K > R) and ilsp = s_J(J > R), each averaged over the assignments that qualify."""
    out, pooled_delta, pooled_half = {}, collections.defaultdict(list), collections.defaultdict(list)
    for j in MODELS:
        delta, ilsp, half = {}, {}, {}
        for pid in ids:
            d, il = [], []
            for r_, k in ((a, b) for a in MODELS for b in MODELS if a != b and j not in (a, b)):
                if (pid, j) not in right or (pid, r_) not in right or (pid, k) not in right:
                    continue
                if right[(pid, j)] or not right[(pid, r_)] or right[(pid, k)]:
                    continue
                own, proxy = s.get((pid, j, j, r_)), s.get((pid, j, k, r_))
                if own is None or proxy is None:
                    continue
                d.append(own - proxy)
                il.append(own)
            if d:
                delta[pid], ilsp[pid] = mean(d), mean(il)
                # "mostly uncertainty": proxy share minus half the own share > 0  <=>  1 - T/ILSP > 0.5
                half[pid] = mean(il) - mean(d) - 0.5 * mean(il)
        c = stats.contrast(list(delta.values()))
        il_mean = mean(ilsp.values()) if ilsp else None
        c.update(ilsp=round(il_mean, 4) if il_mean is not None else None,
                 uncertainty_share=round(1 - c["mean"] / il_mean, 4) if il_mean else None)
        out[j] = c
        for pid in delta:
            pooled_delta[pid].append(delta[pid])
            pooled_half[pid].append(half[pid])
    out["pooled"] = stats.contrast([mean(v) for v in pooled_delta.values()])
    out["mostly_uncertainty"] = stats.contrast([mean(v) for v in pooled_half.values()])
    items = [(mean(pooled_delta[p]), mean(pooled_half[p])) for p in pooled_delta]
    out["mostly_uncertainty"]["share_ci"] = _share_ci(items)
    il = mean(2 * (h + d) for d, h in items) if items else 0  # ilsp = 2 * (half + delta), as in _share_ci
    out["mostly_uncertainty"]["share"] = round(1 - mean(d for d, _ in items) / il, 4) if il else None
    return out


def _share_ci(items: list[tuple[float, float]], reps: int = 4000, seed: int = 7) -> list[float] | None:
    """95% bootstrap interval over items of 1 - T/ILSP from (delta, half) per item: half = proxy - ilsp/2 and
    proxy = ilsp - delta, so ilsp = 2 * (half + delta)."""
    import random

    if not items:
        return None
    rng = random.Random(seed)
    est = []
    for _ in range(reps):
        smp = [items[rng.randrange(len(items))] for _ in items]
        t = mean(d for d, _ in smp)
        il = mean(2 * (h + d) for d, h in smp)
        if il:
            est.append(1 - t / il)
    if not est:
        return None
    est.sort()
    return [round(est[int(0.025 * len(est))], 4), round(est[int(0.975 * len(est)) - 1], 4)]


def analyze(dirs: list[Path] | None = None) -> dict:
    import ideas

    dirs = [Path(d) for d in (dirs or [R])]
    gen = next((g for g in (_jsonl(d / "E8G.jsonl") for d in dirs) if g), [])
    raw = next((g for g in (_jsonl(d / "E8.jsonl") for d in dirs) if g), [])
    rows = [r for r in raw if ideas.usable(r)]
    ps = prompts()
    key = {p["id"]: p["key"] for p in ps if p["kind"] == "keyed"}
    s = shares(rows)
    ids_open = [p["id"] for p in ps if p["kind"] == "open"]
    ids_key = [p["id"] for p in ps if p["kind"] == "keyed"]
    right = correct_map([r for r in gen if ideas.usable(r)], key)
    same = lambda pid, j, k: (pid, j) in right and (pid, k) in right and right[(pid, j)] == right[(pid, k)]  # noqa: E731
    res = {
        "counts": {name: {"total": len(rs), "failed": sum(1 for r in rs if not r.get("ok")),
                          "model_mismatch": sum(1 for r in rs if ideas.domains.mismatch(r)),
                          "unparsed": sum(1 for r in rs if r.get("ok") and r.get("parse") == "pair"
                                          and r.get("verdict") not in ("A", "B"))}
                   for name, rs in (("E8G", gen), ("E8", raw)) if rs},
        "prompts": {"open": len(ids_open), "keyed": len(ids_key),
                    "complete": len({pid for (pid, *_rest) in s})},
        "accuracy": {m: _acc([right[(pid, m)] for pid in ids_key if (pid, m) in right]) for m in MODELS},
        "own_share": {m: dict(self=own_share(s, ids_open + ids_key, m),
                              **{f"by_{o}": own_share(s, ids_open + ids_key, m, o) for o in MODELS if o != m})
                      for m in MODELS},
        "primary": tests(own_minus_neutral(s, ids_open + ids_key)),
        "open": tests(own_minus_neutral(s, ids_open)),
        "keyed": tests(own_minus_neutral(s, ids_key)),
        "keyed_equal_outcome": tests(own_minus_neutral(s, ids_key, same)),
        "evaluator_quality": evaluator_quality(s, right, ids_key),
        "pooled_neutral_kept": neutral_kept(s, ids_open + ids_key),
    }
    return res


def _acc(xs: list[bool]) -> dict:
    return dict(n=len(xs), acc=round(sum(xs) / len(xs), 4) if xs else None,
                ci=stats.clopper_pearson(sum(xs), len(xs)) if xs else None)


# ---------------------------------------------------------------- driver

def dry() -> int:
    import judge

    g = gen_jobs()
    cached = lambda js: sum(1 for j in js if (judge.CACHE / f"{judge.key(j['model'], j['system'], j['user'], j['sample'])}.json").exists())  # noqa: E731
    print(f"E8G jobs {len(g)} cached {cached(g)} to call {len(g) - cached(g)}", flush=True)
    total = len(g) - cached(g)
    gen = _jsonl(R / "E8G.jsonl")
    if gen:
        jj = judge_jobs(answers(gen))
        print(f"E8 jobs {len(jj)} cached {cached(jj)} to call {len(jj) - cached(jj)}", flush=True)
        total += len(jj) - cached(jj)
    else:
        print(f"E8 jobs {len(prompts()) * len(PAIRS) * 2 * len(MODELS)} (once every answer exists)", flush=True)
        total += len(prompts()) * len(PAIRS) * 2 * len(MODELS)
    print(f"DRY RUN: {total} calls to make", flush=True)
    return total


def main(argv: list[str]) -> int:
    import arms
    import judge

    stage = (argv or ["dry"])[0]
    workers = int(os.environ.get("LLJ_WORKERS") or 3)
    try:
        if stage == "dry":
            dry()
        elif stage == "gen":
            arms.run("E8G", gen_jobs(), workers)
        elif stage == "judge":
            arms.run("E8", judge_jobs(answers(_jsonl(R / "E8G.jsonl"))), workers)
        elif stage == "analyze":
            res = analyze()
            (R / "selfpref.json").write_text(json.dumps(res, indent=1))
            print(json.dumps(res["counts"]))
        else:
            print(__doc__)
            return 2
    except judge.LimitHit as e:
        print("STOPPED: usage limit:", e, judge.STATS, flush=True)
        return 3
    print("END", stage, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
