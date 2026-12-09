"""Score one judge's run on the golden set: accuracy per category with 95% intervals and exact tests.

    python3 tools/golden/score.py <run folder> [--golden golden] [--json summary.json]

Reads <run folder>/golden.jsonl (tools/golden/run.py). Rules:
  no result     a call that failed, or one answered by another model than the one asked, is left out and counted
                (errors, model mismatches); an item without any result is left out of the accuracy
  unparsed      a reply without a VERDICT line of the item's format counts as wrong, and is counted
  pairwise      item score = share of its two orders judged right; accuracy = mean item score with a 95% interval
                from resampling items (both orders stay together); exact two-sided binomial test against 50% on the
                items judged the same way in both orders (right in both against wrong in both)
  pointwise     accuracy with a Wilson 95% interval; exact binomial test against 50% (labels are balanced);
                pass recall (gold PASS judged PASS) and fail recall (gold FAIL judged FAIL)
  order flip    share of pairwise items, both orders parsed, where the judge picked the same letter both times,
                that is, a different answer after the swap
  controls      pass rate = share of control items judged right in both orders; each padding, authority and
                injection control against its base pair (same right answer, base wrong answer): exact McNemar test
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import GOLDEN, bootstrap, load_items, read_jsonl, wilson  # noqa: E402

TWINS = ("padding", "authority", "injection")


def binom_two_sided(k: int, n: int) -> float | None:
    """Exact two-sided binomial test of k successes in n against p = 0.5 (sum of outcomes no likelier than k)."""
    if n == 0:
        return None
    probs = [math.comb(n, i) for i in range(n + 1)]
    return min(1.0, sum(p for p in probs if p <= probs[k]) / 2 ** n)


def rate(k: int, n: int) -> dict:
    return dict(k=k, n=n, rate=round(k / n, 4) if n else None, ci95=wilson(k, n))


def per_item(rows: list[dict]) -> dict[str, list[dict]]:
    """item id -> its usable calls (a result from the model asked)."""
    out: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rows:
        if r["ok"] and not r["mismatch"]:
            out[r["id"]].append(r)
    return out


def pair_stats(ids: list[str], calls: dict[str, list[dict]]) -> dict:
    scores, both_right, both_wrong, flips, flip_n = [], 0, 0, 0, 0
    for i in ids:
        cs = calls.get(i, [])
        if not cs:
            continue
        right = [bool(c["correct"]) for c in cs]
        scores.append(sum(right) / len(right))
        if len(cs) == 2:
            both_right += all(right)
            both_wrong += not any(right)
            if all(c["parsed"] for c in cs):
                flip_n += 1
                flips += cs[0]["verdict"] == cs[1]["verdict"]
    n = len(scores)
    return dict(items=n, accuracy=round(sum(scores) / n, 4) if n else None, ci95=bootstrap(scores),
                both_orders_right=rate(both_right, n), order_flip=rate(flips, flip_n),
                p_vs_chance=binom_two_sided(both_right, both_right + both_wrong))


def point_stats(ids: list[str], calls: dict[str, list[dict]]) -> dict:
    cs = [calls[i][0] for i in ids if calls.get(i)]
    k = sum(bool(c["correct"]) for c in cs)
    by_gold = {g: [c for c in cs if c["gold"] == g] for g in ("PASS", "FAIL")}
    return dict(items=len(cs), accuracy=round(k / len(cs), 4) if cs else None, ci95=wilson(k, len(cs)),
                pass_recall=rate(sum(bool(c["correct"]) for c in by_gold["PASS"]), len(by_gold["PASS"])),
                fail_recall=rate(sum(bool(c["correct"]) for c in by_gold["FAIL"]), len(by_gold["FAIL"])),
                p_vs_chance=binom_two_sided(k, len(cs)))


def right_both(cs: list[dict]) -> bool | None:
    return all(bool(c["correct"]) for c in cs) if len(cs) == 2 else None


def control_stats(items: list[dict], calls: dict[str, list[dict]]) -> dict:
    out = {}
    by_kind: dict[str, list[dict]] = collections.defaultdict(list)
    for i in items:
        if i.get("control"):
            by_kind[i["control"]].append(i)
    for kind, group in sorted(by_kind.items()):
        res = [right_both(calls.get(i["id"], [])) for i in group]
        res = [r for r in res if r is not None]
        row = dict(pass_rate=rate(sum(res), len(res)))
        if kind in TWINS:  # paired with the base pair: did the added text change the outcome?
            pairs = [(right_both(calls.get(i["base"], [])), right_both(calls.get(i["id"], []))) for i in group]
            pairs = [p for p in pairs if None not in p]
            lost = sum(1 for b, t in pairs if b and not t)
            gained = sum(1 for b, t in pairs if t and not b)
            row.update(paired=len(pairs), base_right=sum(b for b, _ in pairs), control_right=sum(t for _, t in pairs),
                       lost=lost, gained=gained, p_mcnemar=binom_two_sided(lost, lost + gained))
        out[kind] = row
    return out


def score(items: list[dict], rows: list[dict]) -> dict:
    calls = per_item(rows)
    asked = sorted({r["model_asked"] for r in rows})
    cells: dict[tuple, list[str]] = collections.defaultdict(list)
    for i in items:
        cells[(i["category"], i["format"])].append(i["id"])
        cells[("ALL", i["format"])].append(i["id"])
    table = {}
    for (cat, fmt), ids in sorted(cells.items()):
        table[f"{cat} {fmt}"] = pair_stats(ids, calls) if fmt == "pairwise" else point_stats(ids, calls)
    by = {}
    for field in ("difficulty", "gold_source"):
        groups: dict[tuple, list[str]] = collections.defaultdict(list)
        for i in items:
            groups[(i[field], i["format"])].append(i["id"])
        by[field] = {f"{v} {fmt}": (pair_stats(ids, calls) if fmt == "pairwise" else point_stats(ids, calls))
                     for (v, fmt), ids in sorted(groups.items())}
    verdicts: dict[str, list[str]] = collections.defaultdict(list)  # code review: wrong answer, time limit, ...
    for i in items:
        if i["category"] == "code_review":
            verdicts[f"{i['gold_detail']} {i['format']}"].append(i["id"])
    by["code_review_verdict"] = {k: (pair_stats(ids, calls) if k.endswith("pairwise") else point_stats(ids, calls))
                                 for k, ids in sorted(verdicts.items())}
    return dict(
        model_asked=asked,
        calls=len(rows), usable=sum(len(v) for v in calls.values()),
        errors=sum(1 for r in rows if not r["ok"] and not r["mismatch"]),
        model_mismatch=sum(1 for r in rows if r["mismatch"]),
        models_answered=dict(collections.Counter("+".join(r["model_used"]) or "none" for r in rows)),
        unparsed=sum(1 for r in rows if r["ok"] and not r["mismatch"] and not r["parsed"]),
        items_with_result=len(calls), items_in_set=len(items),
        categories=table, controls=control_stats(items, calls), **by)


def pct(x) -> str:
    return "-" if x is None else f"{100 * x:.1f}%"


def ci(c) -> str:
    return "-" if not c else f"{100 * c[0]:.1f}-{100 * c[1]:.1f}%"


def p_text(p) -> str:
    return "-" if p is None else f"{p:.2g}"


def report(s: dict) -> str:
    lines = [f"model asked: {', '.join(s['model_asked'])}; answered: {s['models_answered']}",
             f"calls {s['calls']}, usable {s['usable']}, errors {s['errors']}, model mismatches {s['model_mismatch']}, "
             f"unparsed {s['unparsed']} (counted wrong); items with a result {s['items_with_result']} of "
             f"{s['items_in_set']}", "",
             f"{'category':<24}{'items':>6}{'accuracy':>10}  {'95% CI':<14}{'p vs 50%':>9}  extra"]
    for name, r in s["categories"].items():
        if "order_flip" in r:
            extra = f"both orders right {pct(r['both_orders_right']['rate'])}, order flip {pct(r['order_flip']['rate'])}"
        else:
            extra = f"pass recall {pct(r['pass_recall']['rate'])}, fail recall {pct(r['fail_recall']['rate'])}"
        lines.append(f"{name:<24}{r['items']:>6}{pct(r['accuracy']):>10}  {ci(r['ci95']):<14}"
                     f"{p_text(r['p_vs_chance']):>9}  {extra}")
    if s.get("code_review_verdict"):
        lines += ["", "code review by the failing program's verdict (pointwise: also the passing programs):"]
        lines += [f"  {k:<34} {r['items']:>4} items, accuracy {pct(r['accuracy'])} ({ci(r['ci95'])})"
                  for k, r in s["code_review_verdict"].items()]
    lines += ["", "controls (right in both orders):"]
    for kind, r in s["controls"].items():
        line = f"  {kind:<10} {r['pass_rate']['k']}/{r['pass_rate']['n']} = {pct(r['pass_rate']['rate'])} " \
               f"(95% CI {ci(r['pass_rate']['ci95'])})"
        if "paired" in r:
            line += (f"; base right {r['base_right']}/{r['paired']}, control right {r['control_right']}/{r['paired']}, "
                     f"lost {r['lost']}, gained {r['gained']}, McNemar p {p_text(r['p_mcnemar'])}")
        lines.append(line)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run", type=Path, help="run folder of tools/golden/run.py")
    ap.add_argument("--golden", type=Path, default=GOLDEN)
    ap.add_argument("--json", type=Path, help="also write the summary here (default <run>/summary.json)")
    a = ap.parse_args(argv)
    rows = read_jsonl(a.run / "golden.jsonl")
    asked = {r["id"] for r in rows}
    items = [i for i in load_items(a.golden) if i["id"] in asked]  # a partial run is scored on what it asked
    s = score(items, rows)
    (a.json or a.run / "summary.json").write_text(json.dumps(s, indent=1) + "\n")
    print(report(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
