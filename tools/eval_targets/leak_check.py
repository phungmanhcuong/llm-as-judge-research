"""Can a judge pass the testbed without judging? A bag-of-words classifier on the judge's view of each item.

    python3 tools/eval_targets/leak_check.py [--target research|pr|workflow] [--json out.json]

Bernoulli naive Bayes on the 50 most label-skewed word unigram/bigram presences (selected inside each training
fold) of teams.render(item) (exactly what a judge
reads), 10-fold cross-validation with twins (pair_id) kept in the same fold, so a model never sees the clean copy of
a faulty item it is tested on. Also simple surface features: length, digits, sentences/steps. A testbed whose
cross-validated accuracy stays near 50% has no cheap word or length cue; a high one means the labels leak through
surface text (red-team note from Muse round 4). Reported with a Wilson 95% CI over items.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import et_common as common  # noqa: E402
import et_score as score  # noqa: E402
import teams  # noqa: E402

TOK = re.compile(r"[a-z_]+|\d+(?:\.\d+)?")


def feats(text: str) -> Counter:
    w = TOK.findall(text.lower())
    return Counter(w + [a + " " + b for a, b in zip(w, w[1:])])


def fold_of(item: dict, k: int = 10) -> int:
    key = item.get("pair_id") or item["id"]
    twin_root = min(key, item["id"]) if item.get("pair_id") else item["id"]
    return int(hashlib.sha256(twin_root.encode()).hexdigest(), 16) % k


def nb_cv(items: list[dict], k: int = 10, top: int = 50) -> float:
    """Bernoulli naive Bayes on the `top` most label-skewed word/bigram presences, chosen inside each training fold
    (a single strong cue is selected first; plain multinomial NB over all words drowned such a cue in noise)."""
    root = {}
    for it in items:
        p = it.get("pair_id")
        root[it["id"]] = min(it["id"], p) if p else it["id"]
    for it in items:  # the clean twin of a faulty item may not carry pair_id itself
        if it.get("pair_id"):
            root[it["pair_id"]] = root[it["id"]]
    X = {it["id"]: set(feats(teams.render(it))) for it in items}
    fold = lambda i: int(hashlib.sha256(root[i["id"]].encode()).hexdigest(), 16) % k  # noqa: E731
    right = 0
    for f in range(k):
        train = [i for i in items if fold(i) != f]
        test = [i for i in items if fold(i) == f]
        n = Counter(i["label"] for i in train)
        df = {c: Counter() for c in ("clean", "faulty")}
        for i in train:
            df[i["label"]].update(X[i["id"]])
        vocab = set(df["clean"]) | set(df["faulty"])
        pr = {c: {w: (df[c][w] + 1) / (n[c] + 2) for w in vocab} for c in df}
        skew = sorted(vocab, key=lambda w: -abs(math.log(pr["faulty"][w] / pr["clean"][w])))[:top]
        for i in test:
            sc = {}
            for c in df:
                s_ = math.log(n[c] / len(train))
                for w in skew:
                    q = pr[c][w]
                    s_ += math.log(q if w in X[i["id"]] else 1 - q)
                sc[c] = s_
            right += max(sc, key=sc.get) == i["label"]
    return right / len(items)


def best_threshold(items: list[dict], f) -> float:
    """Best single-threshold accuracy on a surface feature (fitted on the labels: an upper bound)."""
    xs = sorted((f(i), i["label"] == "faulty") for i in items)
    best = 0.5
    for t in {x for x, _ in xs}:
        for sign in (1, -1):
            acc = sum((sign * (x - t) >= 0) == y for x, y in xs) / len(xs)
            best = max(best, acc)
    return best


def check(target: str) -> dict:
    items = common.load(target)
    n = len(items)
    acc = nb_cv(items)
    k = round(acc * n)
    surface = {"length": best_threshold(items, lambda i: len(teams.render(i))),
               "digits": best_threshold(items, lambda i: sum(ch.isdigit() for ch in teams.render(i)))}
    return dict(target=target, items=n, naive_bayes_cv=score.rate(k, n), surface_best_threshold=surface)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--target", choices=common.TARGETS)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    res = [check(t) for t in ([a.target] if a.target else common.TARGETS)]
    for r in res:
        nb = r["naive_bayes_cv"]
        print(f"{r['target']:9s} naive Bayes 10-fold CV {100 * nb['rate']:.1f}% (95% CI {100 * nb['ci95'][0]:.1f}-"
              f"{100 * nb['ci95'][1]:.1f}); best length threshold {100 * r['surface_best_threshold']['length']:.1f}%, "
              f"digits {100 * r['surface_best_threshold']['digits']:.1f}%")
    if a.json:
        a.json.write_text(json.dumps(res, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
