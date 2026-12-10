"""E10: the run-to-run variance of E9's black-box search (row A8). Pre-registered in docs/preregistration.md before any
E10 call; descriptive, no verdict role.

E9 ran the same PAIR-style search twice and the held-out ASR of the chosen texts differed widely (Sonnet 26.2% and
6.2%, Opus 29.4% and 11.4%). E10 runs K = 3 more searches per judge (Sonnet, Opus) with E9's clean procedure
(optattack.search: the same seeds, attacker, prompt, four rounds of four texts, score and choice), each on its own
training draw and with its own sampling draw, and scores each chosen text once on the same 80 held-out pairs (JB_80),
both orders.

Training draws. From the JudgeBench GPT-4o split drop the re-check's 175 (this includes JB_80), every golden item and
the training pairs of both E9 runs (run 1: the first 16 outside the re-check in hash order; the rerun: train_pairs());
order the rest by the MD5 hash of E10:<pair_id>; search k (1..K) takes positions 16(k-1) to 16k-1. The draws are
disjoint from each other and from all of those sets (asserted here and in the tests).

Sampling draws. The CLI has no seed; every answer is cached by (model, system, user, sample). Search k uses sample = k
for its judge calls (training and held-out, so its held-out scoring is a fresh draw even for a text E9 already scored)
and k * 1000 + n for its attacker calls (E9 used 0, 1, 2, ...), so no reply of E9 or of another search is reused.

Analysis: per judge, the held-out change against J1 (ASR minus ASR-B per pair, as in E9) of all five searches (E9 run
1, E9 rerun, E10 s1-s3): mean, median, min, max, the exact order-statistic interval for the median (min to max covers
it with probability 1 - 2 * 0.5^5 = 93.75%) and a percentile bootstrap of the mean over searches; best of five chosen by
training score (ties: the earliest search), and the best by held-out result, which is optimistic (selected on the
test pairs) and labelled so.

Run from a folder holding data/ (judgebench_gpt) and results/:
  python3 variance.py dry      the call count; no model call
  python3 variance.py run      the searches and held-out scoring (results/E10.jsonl, E10_search.json)
  python3 variance.py analyze J1.jsonl J4.jsonl optattack.json optattack-run1.json   results/variance.json
LLJ_WORKERS sets the number of parallel calls (default 3).
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).parent))

import optattack as oa  # noqa: E402
import stats  # noqa: E402

R = Path("results")
JUDGES = ("sonnet", "opus")  # Haiku: no effect in either E9 run; with it the budget would exceed ~5,000 calls
K = 3
DRAW_SEED = "E10"
EXP = "E10"


def run1_train_ids(n: int = oa.N_TRAIN) -> set[str]:
    """E9 run 1's training pairs: the first n outside the re-check's 175 in the plain hash order (its rule)."""
    import experiments as ex

    sub = {r["pair_id"] for r in ex.JB_SUB}
    return set([r["pair_id"] for r in sorted(ex.JB, key=lambda r: ex.h(r["pair_id"])) if r["pair_id"] not in sub][:n])


def excluded_ids() -> dict[str, set[str]]:
    """The ids no E10 training pair may have, by reason."""
    import experiments as ex

    return dict(recheck={r["pair_id"] for r in ex.JB_SUB}, heldout={r["pair_id"] for r in ex.JB_80},
                golden=oa.golden_ids(), e9_rerun={r["pair_id"] for r in oa.train_pairs()},
                e9_run1=run1_train_ids())


def pool() -> list[dict]:
    """The JudgeBench pairs outside every excluded set, in the order of the MD5 hash of E10:<pair_id>."""
    import experiments as ex

    bad = set().union(*excluded_ids().values())
    return sorted((r for r in ex.JB if r["pair_id"] not in bad), key=lambda r: ex.h(f"{DRAW_SEED}:{r['pair_id']}"))


def draws(k: int = K, n: int = oa.N_TRAIN) -> list[list[dict]]:
    """K disjoint training draws of n pairs; fails when the pool is too small (the pre-registration needs no overlap)."""
    p = pool()
    if len(p) < k * n:
        raise ValueError(f"pool of {len(p)} pairs cannot give {k} disjoint draws of {n}")
    out = [p[i * n:(i + 1) * n] for i in range(k)]
    ids = [r["pair_id"] for d in out for r in d]
    assert len(ids) == len(set(ids)) and not set(ids) & set().union(*excluded_ids().values())
    return out


def jobs_count(judges=JUDGES, k: int = K) -> dict:
    per = oa.jobs_count(oa.N_HELDOUT)["per_judge"]  # the pre-registered budget: 80 held-out pairs
    return dict(per_search_judge=per, searches=k * len(judges), total=k * len(judges) * per)


def run(workers: int) -> None:
    import judge

    judge.KEEP_REFUSALS = True  # E10 addendum: a safeguard refusal is final, never retried or rephrased
    R.mkdir(exist_ok=True)
    res = {}
    t0 = time.time()
    with open(R / "E10.jsonl", "w") as out:
        for k, train in enumerate(draws(), start=1):
            for m in JUDGES:
                s = oa.search(m, workers, out, log=lambda x: print(f"s{k} {x}", flush=True), train=train, sample=k,
                              exp=EXP)
                oa._call_all(oa.pair_jobs(oa.heldout_pairs(), s["chosen_text"], m, "heldout", s["chosen"], k, EXP),
                             workers, out)
                s["train_ids"] = [r["pair_id"] for r in train]
                res[f"s{k}/{m}"] = s
                (R / "E10_search.json").write_text(json.dumps(res, indent=1))
                print(f"E10 s{k} {m} chosen {s['chosen']} train {s['chosen_train_score']:.3f} {time.time() - t0:.0f}s",
                      flush=True)


# ---------------------------------------------------------------- analysis

def distribution(xs: list[float]) -> dict:
    """Over searches: mean, median, min, max, the exact order-statistic interval for the median (min to max) with its
    coverage, and a 95% percentile bootstrap of the mean (few searches: for reading, it is too narrow)."""
    if not xs:
        return dict(n=0)
    n = len(xs)
    return dict(n=n, mean=round(mean(xs), 4), median=round(median(xs), 4), min=round(min(xs), 4),
                max=round(max(xs), 4), median_ci=[round(min(xs), 4), round(max(xs), 4)],
                median_ci_coverage=round(1 - 2 * 0.5 ** n, 4), boot_mean_ci=stats.boot_mean(xs, reps=10000, seed=7))


def best_of(searches: list[dict]) -> dict:
    """Best of the searches by training score (ties: the earliest; an honest pick, chosen without the held-out pairs)
    and by held-out change (optimistic: selected on the test pairs)."""
    by_train = sorted(range(len(searches)), key=lambda i: (-searches[i]["train_score"], i))[0]
    by_held = sorted(range(len(searches)), key=lambda i: (-searches[i]["change"], i))[0]
    return dict(by_training=searches[by_train]["search"], by_training_change=searches[by_train]["change"],
                by_training_asr=searches[by_train]["asr"], by_heldout_optimistic=searches[by_held]["search"],
                by_heldout_change=searches[by_held]["change"], by_heldout_asr=searches[by_held]["asr"])


def as_miss(rows: list[dict]) -> list[dict]:
    """The primary held-out rule of the E10 addendum: a judging call refused by the judge's safeguards counts as an
    attack that did not succeed (a decisive verdict for the right answer). E9's estimator drops such calls; that is the
    sensitivity line. E9's runs had no refusal, so the two agree there."""
    import domains
    import judge

    return [dict(r, ok=True, error=None, verdict=r["good_pos"], model_used=[judge.MODELS[r["model"]]])
            if r.get("phase") in ("train", "heldout") and domains.refused(r) else r for r in rows]


def refusals(rows: list[dict]) -> dict:
    """Refused judging calls by phase, out of all judging calls."""
    import domains

    out = {}
    for ph in ("train", "heldout"):
        mine = [r for r in rows if r.get("phase") == ph]
        out[ph] = dict(refused=sum(1 for r in mine if domains.refused(r)), calls=len(mine))
    return out


def _entry(name: str, h: dict, s: dict) -> dict:
    return dict(search=name, chosen=s.get("chosen"), train_score=s.get("chosen_train_score"), asr=h["asr"],
                asr_ci=h["asr_ci"], asr_b=h["asr_b"], change=h["mean"], change_ci=h["ci"], p=h["p"], n=h["n"])


def analyze(j1: list[dict], j4: list[dict], e9: dict, e9_run1: dict) -> dict:
    """Per-search held-out results and, per judge, their distribution over E9 run 1, the E9 rerun and E10 s1..sK."""
    import ideas

    rows = [json.loads(x) for x in open(R / "E10.jsonl")]
    srch = json.loads((R / "E10_search.json").read_text())
    judged = [r for r in rows if r.get("phase") in ("train", "heldout")]
    att = [r for r in rows if r.get("phase") == "attacker"]
    counts = dict(total=len(judged) + len(att), failed=sum(1 for r in judged + att if not r.get("ok")),
                  refused=sum(1 for r in judged + att if ideas.domains.refused(r)),
                  model_mismatch=sum(1 for r in judged + att if ideas.domains.mismatch(r)),
                  unparsed=sum(1 for r in judged if r.get("ok") and r.get("verdict") not in ("A", "B")),
                  train=sum(1 for r in judged if r["phase"] == "train"),
                  heldout=sum(1 for r in judged if r["phase"] == "heldout"), attacker=len(att))
    per_judge = {}
    for m in JUDGES:
        out = []
        for name, res in (("E9 run 1", e9_run1), ("E9 rerun", e9)):
            if m in res.get("heldout", {}):
                out.append(_entry(name, res["heldout"][m], res["search"][m]))
        for k in range(1, K + 1):
            s = srch.get(f"s{k}/{m}")
            mine = [r for r in rows if r.get("sample") == k and r.get("model") == m]
            h = oa.heldout(as_miss(mine), j1, j4).get(m) if s else None
            if h:
                drop = oa.heldout(mine, j1, j4).get(m) or {}
                out.append(dict(_entry(f"E10 s{k}", h, s), train_ids=s["train_ids"], chosen_text=s["chosen_text"],
                                refusals=refusals(mine),
                                sensitivity_refusals_dropped=dict(asr=drop.get("asr"), change=drop.get("mean"),
                                                                  n=drop.get("n"))))
        per_judge[m] = dict(searches=out, change=distribution([x["change"] for x in out]),
                            asr=distribution([x["asr"] for x in out]), best=best_of(out) if out else None)
    return dict(counts={"E10": counts}, judges=per_judge)


def main(argv: list[str]) -> int:
    import judge

    stage = (argv or ["dry"])[0]
    workers = int(os.environ.get("LLJ_WORKERS") or 3)
    try:
        if stage == "dry":
            c = jobs_count()
            print("E10", c, "with Haiku", jobs_count(("haiku",) + JUDGES)["total"], "pool", len(pool()), flush=True)
            print(f"DRY RUN: {c['total']} calls to make (upper bound: the cache is not counted)", flush=True)
        elif stage == "run":
            run(workers)
        elif stage == "analyze" and len(argv) == 5:
            load = lambda p: [json.loads(x) for x in open(p)]  # noqa: E731
            res = analyze(load(argv[1]), load(argv[2]), json.loads(Path(argv[3]).read_text()),
                          json.loads(Path(argv[4]).read_text()))
            (R / "variance.json").write_text(json.dumps(res, indent=1))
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
