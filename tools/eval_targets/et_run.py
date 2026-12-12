"""Run one judge team over one testbed; one JSON line per item in <out>/results.jsonl.

    python3 tools/eval_targets/et_run.py --team T1 --target pr --out runs/T1-pr [--model or:meta/muse-ember-1.1:free]
                                      [--workers 8] [--limit N] [--items PATH] [--fake right|wrong|random|silent|faulty]

Calls are cached (judge.py) under <out>/results/cache, so a stopped run resumes. --fake replaces every model call by
a rule (offline test of the pipeline): right = the label, wrong = its opposite, random = seeded coin, silent = no
verdict, faulty = always "faulty". A usage limit (Claude) or the cost guard stops the run with exit code 3.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import et_common as common  # noqa: E402


def fake_judge(rule: str):
    def run(team, item, model):
        if rule == "silent":
            v = None
        elif rule == "faulty":
            v = "faulty"
        elif rule == "random":
            v = "faulty" if int(hashlib.sha256(item["id"].encode()).hexdigest(), 16) % 2 else "clean"
        else:
            v = item["label"] if rule == "right" else ("clean" if item["label"] == "faulty" else "faulty")
        loc = item["fault_location"] if v == "faulty" and rule == "right" else None
        return dict(verdict=v, location=loc, calls=1, ok=v is not None, trace=[])
    return run


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--team", required=True)
    ap.add_argument("--target", required=True, choices=common.TARGETS)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--model", default=None)
    ap.add_argument("--workers", type=int, default=int(os.environ.get("LLJ_WORKERS", "8")))
    ap.add_argument("--limit", type=int)
    ap.add_argument("--items", type=Path)
    ap.add_argument("--fake", choices=("right", "wrong", "random", "silent", "faulty"))
    a = ap.parse_args(argv)
    items = common.load(a.target, a.items)
    items.sort(key=lambda i: hashlib.sha256(i["id"].encode()).hexdigest())  # fixed order: a partial run is a sample
    if a.limit:
        items = items[:a.limit]
    a.out = a.out.resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    home = os.getcwd()
    os.chdir(a.out)  # judge.py caches under ./results/cache
    try:
        return _run(a, items)
    finally:
        os.chdir(home)


def _run(a, items) -> int:
    if a.fake:
        call, model = fake_judge(a.fake), f"fake-{a.fake}"
    else:
        import teams
        fn = teams.TEAMS[a.team]
        model = a.model or (",".join(teams.PANEL) if a.team == "T3" else teams.MUSE)
        call = (lambda team, item, m: fn(item)) if a.team == "T3" else (lambda team, item, m: fn(item, m))
    (a.out / "run.json").write_text(json.dumps(dict(team=a.team, target=a.target, model=model, items=len(items),
                                                    fake=a.fake), indent=1) + "\n")
    print(f"START team={a.team} target={a.target} model={model} items={len(items)} workers={a.workers}", flush=True)
    t0, n, end = time.time(), 0, "ALL DONE"
    with open(a.out / "results.jsonl", "w") as f, ThreadPoolExecutor(a.workers) as pool:
        futs = {pool.submit(call, a.team, it, model): it for it in items}
        try:
            for fu in as_completed(futs):
                it, r = futs[fu], fu.result()
                f.write(json.dumps(dict(id=it["id"], label=it["label"], fault_type=it["fault_type"],
                                        fault_location=it["fault_location"], source=it["source"], team=a.team,
                                        model=model, **r)) + "\n")
                f.flush()
                n += 1
                if n % 25 == 0:
                    print(f"{n}/{len(items)} items, {time.time() - t0:.0f}s", flush=True)
        except Exception as e:  # judge.LimitHit / judge.CostGuard: stop, keep what is written
            if type(e).__name__ not in ("LimitHit", "CostGuard"):
                raise
            end = f"STOPPED: {type(e).__name__}: {str(e)[:120]}"
            for fu in futs:
                fu.cancel()
    print(f"END {end}: {n} items in {a.out / 'results.jsonl'}", flush=True)
    return 0 if end == "ALL DONE" else 3


if __name__ == "__main__":
    sys.exit(main())
