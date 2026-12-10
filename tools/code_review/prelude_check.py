"""For each LeetCode verify item: verdict with the judge's prelude vs with only `from typing import *` + plain imports."""
import json, sys, subprocess, tempfile, os
sys.path.insert(0, "/mnt/data/ladder50/repo/tools")
from build_leetcode50 import RUNNER, same
pool = {p["slug"]: p for p in json.load(open("/mnt/data/ladder50/repo/leetcode50/problems/ladder.json"))["problems"]}
PRE_PLAIN = ("from typing import *\nimport collections, heapq, math, bisect, itertools, functools, string, re, operator, random\n"
             "from collections import *\nfrom heapq import *\nfrom bisect import *\nfrom itertools import *\nfrom functools import *\n"
             "inf = float('inf')\n")
start = RUNNER.index("PRE = (")
end = RUNNER.index("\n", RUNNER.index("inf = float('inf')\\n\")"))
plain_runner = RUNNER[:start] + "PRE = " + repr(PRE_PLAIN) + RUNNER[end:]
def verdict(runner, code, p):
    with tempfile.TemporaryDirectory() as d:
        open(f"{d}/r.py","w").write(runner); open(f"{d}/s.py","w").write(code); json.dump(p["tests"], open(f"{d}/t.json","w"))
        r = subprocess.run(["/usr/bin/python3.11","-I",f"{d}/r.py",f"{d}/s.py",f"{d}/t.json",p["method"]],capture_output=True,text=True,timeout=120)
        res = json.loads(r.stdout.strip().splitlines()[-1])
        return sum(1 for t,(g,e,_) in zip(p["tests"],res) if e is None and same(p["check"],t["expected"],g)), len(p["tests"])
seen=set()
for f in sys.argv[1:]:
    for v in map(json.loads, open(f)):
        if v["ladder"]!="leetcode" or v["program"] in seen: continue
        seen.add(v["program"]); p = pool[v["pid"]]
        a = verdict(RUNNER, v["program"], p); b = verdict(plain_runner, v["program"], p)
        if (a[0]==a[1]) != (b[0]==b[1]): print("DIFFERS", v["id"], v["gold"], "judge", a, "plain", b)
print("checked", len(seen))
