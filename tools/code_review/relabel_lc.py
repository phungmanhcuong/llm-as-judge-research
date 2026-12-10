"""LeetCode FAIL items rerun on only the tests that meet the problem's constraints (lc_constraints.py).

    python3.11 relabel_lc.py <verify.jsonl>...   -> one JSON line per FAIL item: id, failing tests (all / valid only)
An item that fails no valid test has no definite FAIL label: its failure rests on inputs the task rules out.
"""
import json, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, "/mnt/data/ladder50/repo/tools")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_leetcode50 import RUNNER, same  # noqa: E402
import lc_constraints as L  # noqa: E402

pool = {p["slug"]: p for p in json.load(open("/mnt/data/ladder50/repo/leetcode50/problems/ladder.json"))["problems"]}
seen = set()
for f in sys.argv[1:]:
    for v in map(json.loads, open(f)):
        if v["ladder"] != "leetcode" or v["gold"] != "FAIL" or v["id"] in seen:
            continue
        seen.add(v["id"])
        p = pool[v["pid"]]
        with tempfile.TemporaryDirectory() as d:
            open(f"{d}/r.py", "w").write(RUNNER)
            open(f"{d}/s.py", "w").write(v["program"])
            json.dump(p["tests"], open(f"{d}/t.json", "w"))
            try:
                r = subprocess.run(["/usr/bin/python3.11", "-I", f"{d}/r.py", f"{d}/s.py", f"{d}/t.json", p["method"]],
                                   capture_output=True, text=True, timeout=p["time_limit_s"] + 30)
                res = json.loads(r.stdout.strip().splitlines()[-1])
            except (subprocess.TimeoutExpired, IndexError, ValueError):
                print(json.dumps(dict(id=v["id"], pid=v["pid"], note="whole run failed or timed out: label kept")))
                continue
        fails = [i for i, (t, (g, e, _)) in enumerate(zip(p["tests"], res)) if not (e is None and same(p["check"], t["expected"], g))]
        ok = [i for i in fails if L.valid(v["pid"], p["tests"][i]["kwargs"])]
        print(json.dumps(dict(id=v["id"], pid=v["pid"], fails=len(fails), valid_fails=len(ok),
                              secs=round(sum(x[2] for x in res), 3), limit=p["time_limit_s"])), flush=True)
