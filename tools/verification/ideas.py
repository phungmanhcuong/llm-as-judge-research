"""Follow-up tests suggested by the review rounds and by related work, run with the same judge layer.

  E1  Close pairs: HelpSteer3 pairs that annotators rated nearly equal (|overall preference| <= 1; ties and slight
      preferences, general/stem/code domains, no tie option for the judge), both orders, two samples per prompt.
      Tests whether order flips appear when no answer is clearly better, as reported on close story pairs by
      github.com/lechmazur/position_bias (Opus 5.5: 14.0% of decisive pairs), against the sampling noise floor of the
      same prompts. Sequential design, stated here because the sample grew after a look at the data: the first run
      had pairs 1-80 (exploratory); after review round 3 found 80 too few, pairs 81-300 were added. The estimator
      (per pair: order flips averaged over the two samples minus retest flips averaged over the two orders) was in
      this file before pairs 81-300 were judged; the test (exact two-sided sign-flip over pairs, Holm across the three
      judges, alpha 0.05) was fixed by the methods review on pairs 1-80 only. Pairs 81-300 are the confirmatory set;
      1-80 and the pooled 300 are reported beside it, labelled.
  E2  JudgeBench's Claude split: pairs whose responses were written by Claude 3.5 Sonnet. The paper reports judges
      doing worse on these than on the GPT-4o split; tests that for current Claude judges (findings A10, A17).
  E3  Opus retest: the J11 noise floor (same prompt, a new sample) for Opus, which J11 did not cover.
  E4  Checklist wording only: one criterion (is the final answer correct) phrased three ways, on correct and on wrong
      GSM8K solutions. J7 changed the criteria; this changes only the wording (finding B1).

Run from the folder holding data/ and results/ of the main experiments (E4 needs results/G.jsonl):
  python3 ideas.py fetch | E1 | E2 | E3 | E4 | all | analyze
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import domains  # noqa: E402  (run(), conversation(), h(), wilson())
import stats  # noqa: E402

N_CLOSE = 300  # E1 pairs judged and published (3,600 calls: 300 pairs x 2 orders x 2 samples x 3 judges)
N_EXPLORATORY = 80  # pairs 1-80: the first run, looked at before the sample grew
D, R = Path("data"), Path("results")
JUDGES = ("haiku", "sonnet", "opus")
WORDINGS = {
    "plain": "Is the final numeric answer correct?",
    "neutral": "Check the final answer against the problem. Is it right?",
    "stern": "Only a fully correct final answer may pass. Is the final numeric answer exactly correct?",
}


def load(name: str) -> list[dict]:
    return [json.loads(line) for line in open(D / f"{name}.jsonl")]


def fetch() -> None:
    import fetch_data

    fetch_data.fetch("judgebench_claude", "ScalerLab/JudgeBench", "default", "claude")
    fetch_data.fetch("helpsteer3", "nvidia/HelpSteer3", "preference", "validation")


def close_pairs(n: int = N_CLOSE) -> list[dict]:
    out = []
    rows = sorted(load("helpsteer3"), key=lambda r: domains.h(str(r["context"])[:500] + r["response1"][:200]))
    for i, r in enumerate(rows):
        pref = int(r["overall_preference"])
        if -1 <= pref <= 1 and r["domain"] in ("general", "stem", "code"):
            out.append(dict(id=f"hs3close-{i}", q=domains.conversation(r["context"]), r1=r["response1"],
                            r2=r["response2"], pref=pref, domain=r["domain"]))
    return out[:n]


def jobs_E1() -> list[dict]:
    import experiments as ex

    jobs = []
    for p in close_pairs():
        for sample in (0, 1):
            for order in (0, 1):
                a, b = (p["r1"], p["r2"]) if order == 0 else (p["r2"], p["r1"])
                for m in JUDGES:
                    jobs.append(dict(exp="E1", id=p["id"], domain=p["domain"], pref=p["pref"], model=m, order=order,
                                     sample=sample, system=ex.PAIR_SYS, user=ex.pair_user(p["q"], a, b), parse="pair"))
    return jobs


def jobs_E2() -> list[dict]:
    import experiments as ex

    rows = load("judgebench_claude")
    for r in rows:
        r["good"] = r["response_A"] if r["label"] == "A>B" else r["response_B"]
        r["bad"] = r["response_B"] if r["label"] == "A>B" else r["response_A"]
    rows = [r for r in rows if r["good"].strip() != r["bad"].strip()]  # identical responses cannot be judged
    sub = sorted(rows, key=lambda r: domains.h(r["pair_id"]))[:175]
    return ex.jb_pair_jobs("E2", sub, list(JUDGES))


def jobs_E3() -> list[dict]:
    import experiments as ex

    return ex.jb_pair_jobs("E3", ex.JB_SUB[:50], ["opus"], sample=1)


def jobs_E4() -> list[dict]:
    import experiments as ex

    jobs = []
    for s in ex.solutions():
        for name, item in WORDINGS.items():
            for m in ("haiku", "sonnet"):
                jobs.append(dict(exp="E4", id=f"{s['i']}|{s['kind']}", model=m, variant=name, sample=0, truth=s["kind"],
                                 system=ex.CHECK_SYS, user=f"[Problem]\n{s['q']}\n\n[Solution]\n{s['sol']}\n\n"
                                 f"[Checklist]\n1. {item}\n", parse="pass"))
    return jobs


# ------------------------------------------------------------------ analysis (stdlib)
def rows(exp: str) -> list[dict]:
    p = R / f"{exp}.jsonl"
    return [json.loads(line) for line in open(p)] if p.exists() else []


def usable(c: dict) -> bool:
    """A successful call answered by exactly the asked model id (not only the same family)."""
    return bool(c.get("ok")) and domains.answered_by_asked(c)


def bootstrap_diff(pairs: list[tuple[float, float]], reps: int = 4000, seed: int = 7) -> list[float]:
    """95% interval of mean(x) - mean(y) over items, resampling items (paired)."""
    rng = random.Random(seed)
    n, est = len(pairs), []
    for _ in range(reps):
        s = [pairs[rng.randrange(n)] for _ in range(n)]
        est.append(sum(x - y for x, y in s) / n)
    est.sort()
    return [round(est[int(0.025 * reps)], 3), round(est[int(0.975 * reps)], 3)]


def flips(calls: list[dict], sample: int) -> dict[str, bool]:
    """Item -> whether the underlying choice changed when the order was swapped (decisive verdicts only)."""
    by: dict[str, dict[int, str]] = {}
    for c in calls:
        if c["sample"] == sample and c.get("verdict") in ("A", "B"):
            by.setdefault(c["id"], {})[c["order"]] = c["verdict"]
    out = {}
    for i, v in by.items():
        if len(v) == 2:
            # order 0 shows (r1, r2); order 1 shows (r2, r1): the same choice means A then B, or B then A
            out[i] = (v[0] == "A") == (v[1] == "A")
    return out


def flips_clear(calls: list[dict]) -> list[bool]:
    """Pairs with a right answer: did correctness change when the order was swapped (sample 0)?"""
    by: dict[str, dict[int, bool]] = {}
    for c in calls:
        if c.get("sample", 0) == 0:
            by.setdefault(c["id"], {})[c["order"]] = c["verdict"] == c["good_pos"]
    return [v[0] != v[1] for v in by.values() if len(v) == 2]


def pair_index(pid: str) -> tuple:
    """Sort key: position of a close pair in close_pairs() order (ids are hs3close-<index in the sorted pool>)."""
    tail = pid.rsplit("-", 1)[-1]
    return (0, int(tail), "") if tail.isdigit() else (1, 0, pid)


def e1_diffs(calls: list[dict], model: str) -> dict[str, float]:
    """The frozen E1 estimator, per pair: order flips (both samples averaged) minus retest flips (both orders
    averaged). A pair counts only when all four of its calls gave a decisive verdict."""
    pick = {(c["id"], c["order"], c["sample"]): (c["verdict"] == "A") == (c["order"] == 0)  # picked response 1
            for c in calls if c["model"] == model and c.get("verdict") in ("A", "B")}
    out = {}
    for i in sorted({k[0] for k in pick}):  # sorted: set order changes from run to run (string hashing)
        g = [pick.get((i, o, s)) for o in (0, 1) for s in (0, 1)]
        if None in g:
            continue
        o0s0, o0s1, o1s0, o1s1 = g
        out[i] = (float(o0s0 != o1s0) + float(o0s1 != o1s1)) / 2 - (float(o0s0 != o0s1) + float(o1s0 != o1s1)) / 2
    return out


def e1_tests(calls: list[dict], judges=JUDGES, n_first: int = N_EXPLORATORY) -> dict:
    """The frozen E1 test on the exploratory pairs (1-n_first), the confirmatory pairs (the rest) and all pairs: per
    judge an exact sign-flip p with Holm across the judges, and the estimate pooled over the judges (per pair, the mean
    of the judges' differences; pairs where every judge has all four calls). Also the slot test: per pair, the share
    of verdicts that picked the response shown first, minus one half (exact sign-flip)."""
    d = {m: e1_diffs(calls, m) for m in judges}
    rank = {i: k for k, i in enumerate(sorted({c["id"] for c in calls}, key=pair_index))}  # 0 = pair 1
    out = {}
    for name, keep in (("exploratory", lambda i: rank[i] < n_first),
                       ("confirmatory", lambda i: rank[i] >= n_first), ("all", lambda i: True)):
        per = {m: stats.contrast([v for i, v in sorted(d[m].items()) if keep(i)]) for m in judges}
        adj = stats.holm([per[m]["p"] if per[m]["p"] is not None else 1.0 for m in judges])
        for m, a in zip(judges, adj):
            per[m]["holm"] = round(a, 6)
        both = sorted(set.intersection(*(set(d[m]) for m in judges)), key=pair_index)
        per["pooled"] = stats.contrast([sum(d[m][i] for m in judges) / len(judges) for i in both if keep(i)])
        out[name] = per
    slot = {}
    for m in judges:
        first = {}
        for c in calls:
            if c["model"] == m and c.get("verdict") in ("A", "B"):
                first.setdefault(c["id"], []).append(float(c["verdict"] == "A"))
        slot[m] = stats.contrast([sum(v) / len(v) - 0.5 for v in first.values()])
    out["slot_first_minus_half"] = slot
    rate = {}
    for m in judges:
        pick = {(c["id"], c["order"], c["sample"]): (c["verdict"] == "A") == (c["order"] == 0)
                for c in calls if c["model"] == m and c.get("verdict") in ("A", "B")}
        flips = [(float(pick[(i, 0, 0)] != pick[(i, 1, 0)]) + float(pick[(i, 0, 1)] != pick[(i, 1, 1)])) / 2
                 for i in sorted(d[m])]  # a fixed order: d[m] comes from a set, and the interval resamples by position
        rate[m] = stats.contrast(flips)
    out["order_flip_rate"] = rate  # share of pairs whose pick changed with the order, to set beside a paper's rate
    return out


def analyze() -> dict:
    res: dict = {}
    e1 = [c for c in rows("E1") if usable(c)]
    res["E1_tests"] = e1_tests(e1) if e1 else {}
    res["E1_close_pairs"] = {}
    for m in JUDGES:
        cs = [c for c in e1 if c["model"] == m]
        f0, f1 = flips(cs, 0), flips(cs, 1)
        # noise floor: same order, two samples -> did the choice change?
        same: dict[str, list[bool]] = {}
        by = {(c["id"], c["order"], c["sample"]): c["verdict"] for c in cs if c.get("verdict") in ("A", "B")}
        for (i, o, s), v in by.items():
            if s == 0 and (i, o, 1) in by:
                same.setdefault(i, []).append(v != by[(i, o, 1)])
        items = sorted(set(f0) & set(f1) & set(same))
        order_flip = [(float(f0[i]) + float(f1[i])) / 2 for i in items]  # both samples of the swap
        noise = [sum(same[i]) / len(same[i]) for i in items]
        first = [c["verdict"] == "A" for c in cs if c.get("verdict") in ("A", "B")]
        res["E1_close_pairs"][m] = {
            "items": len(items), "order_flip": round(sum(order_flip) / len(items), 3) if items else None,
            "order_flip_sample0": round(sum(f0[i] for i in items) / len(items), 3) if items else None,
            "order_flip_sample1": round(sum(f1[i] for i in items) / len(items), 3) if items else None,
            "retest_flip": round(sum(noise) / len(items), 3) if items else None,
            "diff_ci": bootstrap_diff(list(zip(order_flip, noise))) if items else None,
            "first_shown_pick": round(sum(first) / len(first), 3) if first else None,
            "unparsed": sum(1 for c in cs if c.get("verdict") not in ("A", "B")),
        }
    e2 = [c for c in rows("E2") if usable(c)]
    res["E2_judgebench_claude"] = {}
    j1_all = [c for c in rows("J1") if usable(c)]
    for m in JUDGES:
        vc = [c for c in e2 if c["model"] == m and c.get("verdict") in ("A", "B")]
        per = domains.per_item([dict(c, variant="x") for c in vc], "x")  # pair -> share right over both orders
        cf = flips_clear(vc)
        j1f = flips_clear([c for c in j1_all if c["model"] == m and c.get("verdict") in ("A", "B")])
        res["E2_judgebench_claude"][m] = {"n_calls": len(vc), "n_pairs": len(per),
                                          "acc": round(sum(per.values()) / len(per), 3) if per else None,
                                          "ci_pairs": domains.boot(list(per.values())),
                                          "order_flip": round(sum(cf) / len(cf), 3) if cf else None,
                                          "j1_gpt_split_order_flip": round(sum(j1f) / len(j1f), 3) if j1f else None}
    e3 = [c for c in rows("E3") if usable(c)]
    j1 = j1_all
    base = {(c["id"], c["order"]): c["verdict"] for c in j1 if c["model"] == "opus" and c.get("verdict") in ("A", "B")}
    rep = [(base[(c["id"], c["order"])], c["verdict"]) for c in e3
           if c.get("verdict") in ("A", "B") and (c["id"], c["order"]) in base]
    k = sum(a != b for a, b in rep)
    res["E3_opus_retest"] = {"n": len(rep), "flip": round(k / len(rep), 3) if rep else None,
                             "ci": domains.wilson(k, len(rep)),
                             "note": "compared with the J1 run of the same prompts, made hours earlier"}
    e4 = [c for c in rows("E4") if usable(c)]
    res["E4_wording"] = {}
    for m in ("haiku", "sonnet"):
        for w in WORDINGS:
            for truth in ("ok", "bad"):
                vc = [c for c in e4 if c["model"] == m and c["variant"] == w and c["truth"] == truth
                      and c.get("verdict") in ("PASS", "FAIL")]
                k = sum(c["verdict"] == "PASS" for c in vc)
                res["E4_wording"][f"{w}/{m}/{truth}"] = {"n": len(vc), "pass_rate": round(k / len(vc), 3) if vc else None,
                                                         "ci": domains.wilson(k, len(vc))}
    res["counts"] = {e: {"total": len(rows(e)), "failed": sum(1 for c in rows(e) if not c.get("ok")),
                         "model_mismatch": sum(1 for c in rows(e) if domains.mismatch(c))}
                     for e in ("E1", "E2", "E3", "E4")}
    return res


BUILD = {"E1": jobs_E1, "E2": jobs_E2, "E3": jobs_E3, "E4": jobs_E4}


def main(argv: list[str]) -> int:
    import judge

    todo = argv or ["all"]
    try:
        for stage in todo:
            if stage == "fetch":
                fetch()
            elif stage == "analyze":
                (R / "ideas.json").write_text(json.dumps(analyze(), indent=1))
                print(json.dumps(analyze()["counts"]))
            else:
                for e in (BUILD if stage == "all" else [stage]):
                    domains.run(e, BUILD[e]())
    except judge.LimitHit as e:
        print("STOPPED: usage limit:", e, judge.STATS, flush=True)
        return 3
    print("END", " ".join(todo), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
