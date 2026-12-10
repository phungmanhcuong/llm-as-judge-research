"""Build the code-review items: model-written solutions to programming problems, labelled by hidden tests.

The solutions come from a model ladder (one fresh request per problem, no tools) on Codeforces and LeetCode
problems. The gold label is the verdict of the ladder's own scorer on tests the solver never saw. No model opinion
enters a label. Problem statements are copyrighted and are not written to the repository: an item carries the
problem id, its URL and the SHA-256 of the task text; tools/golden/fetch_statements.py rebuilds the text locally.

    python3 tools/golden/code_review.py select --ladder <ladder root> [--laptop <dir>] --work <dir>
    python3 tools/golden/code_review.py rerun  --ladder <ladder root> --work <dir>     # runs the scorers, nice -n 10
        # --limit N stops after N programs (exit 4 while programs are left), --ladders a,b takes these ladders only;
        # tools/golden/rerun_log.py runs this stage one program at a time inside a sandbox and writes the log
    python3 tools/golden/code_review.py build  --ladder <ladder root> --work <dir>     # writes golden/code_review.jsonl

Rules (every one is applied to the stored verdict and again to this script's own rerun; both must agree):
  usable        the run produced a program and the scorer gave a verdict; cut-off replies, server errors and replies
                made of fake tool calls are untested and never used; problem 2045/L is out (its statement lost a
                figure with pseudocode)
  PASS          every hidden test right, and the slowest test took at most 70% of the time limit
  FAIL          wrong answer (a hidden test gives a different output), runtime error (non-zero exit, confirmed not to
                come from the host: a missing third-party module or the stack limit), compile error (a language error,
                not a missing header), or time limit exceeded (slower than twice the limit)
  left out      time verdicts between 70% and 200% of the limit (they change with host load), problems without both
                a usable PASS and a usable FAIL, duplicates of the same program
  per problem   at most 2 solutions per label, the same number of PASS and FAIL
  rerun         a label is used only when this script's rerun gives it again; on the older 16-rung ladder a
                problem whose bench has no brute-force oracle checks samples only, so its PASS never confirms
"""

from __future__ import annotations

import argparse
import functools
import glob
import hashlib
import json
import os
import re
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import sanitize  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "golden" / "code_review.jsonl"
OLD16 = [("2239/E", 3300), ("487/E", 3200), ("566/E", 3200), ("2260/G", 2900), ("10/D", 2800), ("2253/F", 2600),
         ("55/D", 2500), ("868/F", 2500), ("2255/D", 2300), ("11/D", 2200), ("86/D", 2200), ("628/D", 2200),
         ("2262/B", 2000), ("5/C", 1900), ("20/C", 1900), ("607/B", 1900)]
DEFECT = {"2045/L"}
PASS_MARGIN, SLOW_FACTOR = 0.7, 2.0
PER_LABEL = 2
CLOSE_RATING = 2200  # difficulty "close" at this problem rating or above
KIND_ORDER = ["wrong answer", "runtime error", "compile error", "time limit exceeded"]
MISSING_HEADER = re.compile(r"fatal error: .*: No such file or directory")


def h(s) -> int:
    return int(hashlib.md5(str(s).encode()).hexdigest(), 16)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def norm(code: str) -> str:
    """Whitespace-free form of a program, to spot the same program submitted twice."""
    return sha(re.sub(r"\s+", "", code))


def family(model: str) -> str:
    m = (model or "").lower()
    for name in ("fable", "opus", "sonnet", "haiku", "muse"):
        if name in m:
            return name
    return m or "unknown"


# ------------------------------------------------------------------ labels from scorer facts
def label_cf(j: dict | None, verdict: str, compile_log: str = "") -> tuple[str, str] | None:
    """Codeforces pool verdict (judge50.py json) -> (gold, detail), or None when the verdict is not definite."""
    if verdict == "COMPILE-ERROR":
        return None if MISSING_HEADER.search(compile_log) or not compile_log.strip() else ("FAIL", "compile error")
    if not j:
        return None
    if j.get("all_ac"):
        return ("PASS", "all tests passed") if j["max_time"] <= PASS_MARGIN * j["TL"] and not j["resource_only"] else None
    if j["WA"]:
        return "FAIL", "wrong answer"
    if j["RE"]:
        return "FAIL", "runtime error"
    if j["TLE"] and not j["MLE"]:
        return ("FAIL", "time limit exceeded") if j["max_time"] > SLOW_FACTOR * j["TL"] else None
    return None  # memory-limit verdicts depend on the host's allocator


def label_lc(j: dict | None) -> tuple[str, str] | None:
    """LeetCode verdict (judge_lc.py json) -> (gold, detail); the detail of a FAIL is settled by the rerun."""
    if not j or j.get("right") is None:
        return None
    limit = float(j["time_limit_s"])
    if j["verdict"] == "PASS":
        return ("PASS", "all tests passed") if j["seconds"] <= PASS_MARGIN * limit else None
    if j["verdict"] == "FAIL":
        return "FAIL", "wrong answer"
    if j["verdict"] == "TOO-SLOW":
        return ("FAIL", "time limit exceeded") if j["seconds"] > SLOW_FACTOR * limit else None
    return None


def parse_bench(text: str) -> dict[int, dict]:
    """Rows of the old ladder's bench table: rung -> verdict, measured seconds, limit, evidence."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"\|\s*\S+\s*\|\s*(\d+)\s*\|\s*\S+\s*\|\s*([A-Z-]+)(?:\([^)]*\))?\s*\|(.*)", line)
        if m:
            lim = re.search(r"([\d.]+)s\s*[<>]\s*([\d.]+)s limit", m.group(3))
            out[int(m.group(1))] = dict(v=m.group(2), t=float(lim.group(1)) if lim else None,
                                        tl=float(lim.group(2)) if lim else None, ev=m.group(3).strip())
    return out


def label_bench(b: dict | None) -> tuple[str, str] | None:
    """Old 16-rung bench verdict -> (gold, detail). The bench checks samples, generated cases against a brute-force
    oracle and one timed run at the stated maxima."""
    if not b:
        return None
    if b["v"] == "WITHIN-LIMITS":
        return ("PASS", "all tests passed") if b["t"] is not None and b["t"] <= PASS_MARGIN * b["tl"] else None
    if b["v"] == "EXCEEDS-LIMITS":
        return ("FAIL", "time limit exceeded") if b["t"] is not None and b["t"] > SLOW_FACTOR * b["tl"] else None
    if b["v"] == "WRONG-ANSWER":
        ev = b["ev"]
        if "[COMPILE ERROR]" in ev:
            return None if MISSING_HEADER.search(ev) else ("FAIL", "compile error")
        if re.search(r"rc=(?!0\b)-?\d+", ev) or "[TIMEOUT]" in ev:
            return ("FAIL", "runtime error") if "[TIMEOUT]" not in ev else None
        return "FAIL", "wrong answer"
    return None


# ------------------------------------------------------------------ inventory of stored runs
def untested(ladder: Path) -> set[tuple[str, str, str]]:
    """(setting, ladder, problem) of runs the ladder's own record marks as untested (cut off at the output cap, a
    server or safeguard error, fake tool calls instead of code) or answered without a program."""
    path = ladder / "out" / "records.json"
    rows = json.load(open(path)) if path.exists() else []
    return {(r["setting"], r["ladder"], r["pid"]) for r in rows if r["status"].startswith("untested") or r["status"] == "noprog"}


def inventory(ladder: Path, laptop: Path | None) -> list[dict]:
    rows = []
    skip = untested(ladder)
    for f in sorted(glob.glob(f"{ladder}/runs/*/*/*/trace.json")):
        t = json.load(open(f))
        d = Path(f).parent
        lad = t["ladder"]
        if t.get("finish") == "length" or t.get("answered_model") != t.get("model") or \
                (t["setting"], lad, t["item"]) in skip:
            continue  # cut off, answered by another model than the one asked, or marked untested by the ladder
        sol = next((d / x for x in ("sol.cpp", "sol.py") if (d / x).exists()), None)
        rec = dict(src="ladder50", setting=t["setting"], model=t.get("answered_model") or t.get("model"),
                   effort=t.get("effort"), ladder=lad, sol=str(sol) if sol else None, tag=d.name)
        if t["verdict"] in ("NO-RESULT", "NO-PROGRAM", "JUDGE-ERROR") or not sol:
            continue
        if lad == "hard-old":
            rung = int(d.name)
            log = ladder / "runs" / t["setting"] / "hard-old.bench.log"
            b = parse_bench(log.read_text(errors="replace")).get(rung) if log.exists() else None
            rec.update(pid=OLD16[rung - 1][0], rating=OLD16[rung - 1][1], rung=rung, stored=label_bench(b),
                       facts=dict(b, ev=b["ev"][:160]) if b else None)
        elif lad == "leetcode":
            j = json.load(open(d / "judge.json")) if (d / "judge.json").exists() else None
            rec.update(pid=t["item"], rating=t.get("rating"), stored=label_lc(j), facts=j)
        else:
            j = json.load(open(d / "judge.json")) if (d / "judge.json").exists() else None
            log = (d / "compile.log").read_text(errors="replace") if (d / "compile.log").exists() else ""
            facts = {k: v for k, v in j.items() if k not in ("tests", "solution")} if j else dict(compile=log[:300])
            rec.update(pid=t["item"], rating=t.get("rating"), stored=label_cf(j, t["verdict"], log), facts=facts)
        rows.append(rec)
    if laptop and laptop.is_dir():  # earlier 16-rung arms of one model, scored by the same bench on another machine
        for arm in sorted(os.listdir(laptop)):
            log = laptop / ("desc_bench.log" if arm == "desc" else f"{arm}.bench.log")
            if not (laptop / arm).is_dir() or not log.exists():
                continue
            b = parse_bench(log.read_text(errors="replace"))
            for rung in range(1, 17):
                sol = laptop / arm / f"rung{rung:02d}.cpp"
                tf = laptop / arm / f"rung{rung:02d}.trace.json"
                t = json.load(open(tf)) if tf.exists() else {}
                if not sol.exists() or t.get("error") or t.get("finish") == "length":
                    continue
                fb = b.get(rung)
                rows.append(dict(src="laptop16", setting=arm, model=t.get("served_model") or t.get("asked"),
                                 effort=t.get("effort"), ladder="hard-old", sol=str(sol), tag=f"{rung:02d}",
                                 pid=OLD16[rung - 1][0], rating=OLD16[rung - 1][1], rung=rung, stored=label_bench(fb),
                                 facts=dict(fb, ev=fb["ev"][:160]) if fb else None))
    return [r for r in rows if r["pid"] not in DEFECT]


def candidates(rows: list[dict]) -> dict[str, dict[str, list[dict]]]:
    """problem -> {'PASS': [...], 'FAIL': [...]} in the order the rerun tries them. Same program twice: kept once."""
    out: dict[str, dict[str, list[dict]]] = {}
    seen: set[str] = set()
    for r in sorted(rows, key=lambda r: h(r["sol"])):
        if not r.get("stored"):
            continue
        code = Path(r["sol"]).read_text(errors="replace")
        key = f"{r['ladder']}|{r['pid']}|{norm(code)}"
        if key in seen or not code.strip():
            continue
        seen.add(key)
        r["gold"], r["detail"] = r["stored"]
        out.setdefault(f"{r['ladder']}|{r['pid']}", {"PASS": [], "FAIL": []})[r["gold"]].append(r)
    out = {k: v for k, v in out.items() if v["PASS"] and v["FAIL"]}
    for v in out.values():
        v["FAIL"] = diverse(v["FAIL"], lambda r: (KIND_ORDER.index(r["detail"]), h(r["sol"])))
        v["PASS"] = diverse(v["PASS"], lambda r: h(r["sol"]))
    return dict(sorted(out.items()))


def diverse(rows: list[dict], key) -> list[dict]:
    """Order rows so that each next pick differs from the earlier ones in model family, then in failure kind."""
    left, out = sorted(rows, key=key), []
    while left:
        fams = {family(x["model"]) for x in out}
        kinds = {x.get("detail") for x in out}
        best = min(left, key=lambda r: (family(r["model"]) in fams, r.get("detail") in kinds, key(r)))
        out.append(best)
        left.remove(best)
    return out


# ------------------------------------------------------------------ rerun with the ladder's scorers
# The host is shared and loaded, so wall-clock time is not a property of the program. The rerun therefore takes
# correctness from the ladder's scorer with the time limit relaxed, and time from the CPU seconds of the process:
# CPU time does not grow with host load and is never more than wall time, so "CPU time above twice the limit" is
# too slow on an idle host of this speed as well.
RELAX = 8  # time-limit multiplier for the correctness run
HOST_EXC = {"ModuleNotFoundError", "ImportError", "NameError", "MemoryError", "RecursionError"}
PY = os.environ.get("PY_SOLVER") or next((x for x in ("/usr/bin/python3.11", "/usr/local/bin/python3.11")
                                          if os.path.exists(x)), sys.executable)  # as the ladder's scorers choose it


@functools.lru_cache(maxsize=None)
def tool_version(lang: str) -> str:
    """What ran the programs of one language: the solver's Python, or the C++ compiler."""
    cmd = ["g++", "-dumpfullversion"] if lang == "cpp17" else [PY, "-c", "import platform as p; print(p.python_version())"]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.strip()
    except (subprocess.SubprocessError, OSError):
        out = ""
    return f"{'g++' if lang == 'cpp17' else 'python'} {out or 'unknown'}"


def nice(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(["nice", "-n", "10", *cmd], capture_output=True, text=True, **kw)


def cpu_run(cmd: list[str], stdin: str, cpu_cap: int) -> tuple[float, int | None, str]:
    """(CPU seconds, exit code or None when stopped, stderr tail) of one run, stopped once it has used cpu_cap."""
    def limit() -> None:
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_cap, cpu_cap + 1))

    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        p = subprocess.run(["nice", "-n", "10", *cmd], input=stdin, capture_output=True, text=True,
                           timeout=cpu_cap * 30 + 120, preexec_fn=limit)
        code, err = p.returncode, p.stderr[-300:]
    except subprocess.TimeoutExpired:
        code, err = None, "stopped: wall-clock cap"
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    return round(after.ru_utime - before.ru_utime + after.ru_stime - before.ru_stime, 2), code, err


def host_dependent(lang: str, code: int | None, stderr: str) -> bool:
    """A crash that says nothing about the program: a module the host lacks, or (C++) a segmentation fault, which on
    this host can be the 8 MB stack limit that the original judge does not have."""
    if lang == "cpp17":
        return code == -11
    last = stderr.strip().splitlines()[-1] if stderr.strip() else ""
    return code == -11 or last.split(":")[0].split(".")[-1] in HOST_EXC


class Pools:
    """The ladder's problem pools, loaded once (the easy pool is 115 MB)."""

    def __init__(self, ladder: Path):
        self.ladder = ladder
        self.files = {"hard-new": ladder / "repo/descending50/problems/new34.json",
                      "easy": ladder / "repo/ascending50/problems/ladder.json",
                      "leetcode": ladder / "repo/leetcode50/problems/ladder.json"}
        self._rows: dict[str, dict] = {}

    def row(self, lad: str, pid: str) -> dict:
        if lad not in self._rows:
            d = json.load(open(self.files[lad]))
            self._rows[lad] = ({p["slug"]: p for p in d["problems"]} if lad == "leetcode"
                               else {r["row"]["id"]: r["row"] for r in d["rows"]})
        return self._rows[lad][pid]


def compile_cpp(src: Path, binary: Path) -> str:
    """'' when g++ -O2 -std=c++17 builds the file, else the compiler's message."""
    c = nice(["g++", "-O2", "-std=c++17", "-o", str(binary), str(src)])
    return c.stderr[-600:] if c.returncode else ""


def rerun_cf(pools: Pools, r: dict, code: str, lang: str, tmp: Path) -> dict:
    lad, pid = r["ladder"], r["pid"]
    src = tmp / ("sol.cpp" if lang == "cpp17" else "sol.py")
    src.write_text(code)
    cmd = [PY, str(src)]
    if lang == "cpp17":
        err = compile_cpp(src, tmp / "sol")
        if err:
            return dict(label=label_cf(None, "COMPILE-ERROR", err), compile=err[-300:])
        cmd = [str(tmp / "sol")]
    row = pools.row(lad, pid)
    limit = float(row["time_limit"])
    tests = [t["input"].replace("\r\n", "\n") for t in row["official_tests"]]
    if r["detail"] == "time limit exceeded":
        stored = json.load(open(Path(r["sol"]).parent / "judge.json"))["tests"]
        slow = [int(t["test"][4:]) for t in stored if t["verdict"] == "TLE"][:5]
        times = []
        for i in slow:
            times.append(cpu_run(cmd, tests[i], int(SLOW_FACTOR * limit) + 2)[0])
            if times[-1] > SLOW_FACTOR * limit:
                break
        label = ("FAIL", "time limit exceeded") if times and max(times) > SLOW_FACTOR * limit else None
        return dict(label=label, TL=limit, cpu_max=max(times, default=None), tests_timed=len(times))
    out = tmp / "judge.json"
    nice([sys.executable, str(pools.ladder / "repo/tools/judge50.py"), pid, cmd[-1], "--tl-mult", str(RELAX),
          "--json", str(out), "--quiet"], env=dict(os.environ, CF_POOL=str(pools.files[lad])), timeout=14400)
    if not out.exists():
        return dict(label=None, error="scorer wrote no result")
    j = json.load(open(out))
    facts = dict(TL=limit, n_tests=j["n_tests"], **{k: j[k] for k in ("AC", "OKRES", "WA", "TLE", "MLE", "RE")})
    if j["WA"]:
        return dict(label=("FAIL", "wrong answer"), **facts)
    if j["RE"]:
        i = int(next(t for t in j["tests"] if t["verdict"] == "RE")["test"][4:])
        _, exit_code, stderr = cpu_run(cmd, tests[i], int(limit * RELAX) + 2)
        facts.update(exit=exit_code, stderr=stderr[-200:])
        return dict(label=None if host_dependent(lang, exit_code, stderr) else ("FAIL", "runtime error"), **facts)
    if j["AC"] != j["n_tests"]:
        return dict(label=None, note="not all tests compared or over the relaxed limits", **facts)
    cpu = max(cpu_run(cmd, t, int(limit) + 2)[0] for t in tests)
    return dict(label=("PASS", "all tests passed") if cpu <= PASS_MARGIN * limit else None, cpu_max=cpu, **facts)


def rerun_lc(pools: Pools, r: dict, code: str, tmp: Path) -> dict:
    tools = pools.ladder / "repo/tools"
    slug = r["pid"]
    src = tmp / "sol.py"
    src.write_text(code)
    out = nice([sys.executable, str(tools / "judge_lc.py"), str(pools.files["leetcode"]), slug, str(src)], timeout=3600)
    try:
        j = json.loads(out.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        return dict(label=None, error="scorer wrote no result")
    label = label_lc(j)
    if label == ("FAIL", "wrong answer"):
        # the scorer reports a count only: run its own runner once more and read each test's result
        if str(tools) not in sys.path:
            sys.path.insert(0, str(tools))
        from build_leetcode50 import RUNNER, same  # the ladder's runner and answer-comparison rules
        p = pools.row("leetcode", slug)
        (tmp / "r.py").write_text(RUNNER)
        json.dump(p["tests"], open(tmp / "t.json", "w"))
        rr = nice([PY, "-I", str(tmp / "r.py"), str(src), str(tmp / "t.json"), p["method"]],
                  timeout=float(j["time_limit_s"]) * RELAX + 60)
        try:
            res = json.loads(rr.stdout.strip().splitlines()[-1])
        except (IndexError, ValueError):
            return dict(label=None if host_dependent("python3", rr.returncode, rr.stderr) else ("FAIL", "runtime error"),
                        stderr=rr.stderr[-200:], **j)
        errs = sorted({e for _, e, _ in res if e})
        wrong = sum(1 for t, (got, e, _) in zip(p["tests"], res) if e is None and not same(p["check"], t["expected"], got))
        j.update(exceptions=errs, wrong_outputs=wrong)
        if set(errs) & HOST_EXC:
            label = None
        elif not wrong:
            label = ("FAIL", "runtime error") if errs else None
    return dict(label=label, **j)


def rerun_bench(ladder: Path, r: dict, code: str, tmp: Path) -> dict:
    bench = ladder / "repo/descending/bench"
    prob = next((bench / "problems").glob(f"{r['rung']:02d}-*"))
    limit = float(json.load(open(prob / "meta.json")).get("time_limit_s", 2))
    sols = tmp / "sols"
    sols.mkdir()
    src = sols / f"rung{r['rung']:02d}.cpp"
    src.write_text(code)
    err = compile_cpp(src, tmp / "sol")
    if err:
        return dict(label=None if MISSING_HEADER.search(err) else ("FAIL", "compile error"), compile=err[-300:])
    big = subprocess.run([sys.executable, str(prob / "gen_max.py")], capture_output=True, text=True, timeout=600).stdout

    def cpu_at_max() -> float:
        return cpu_run([str(tmp / "sol")], big, int(SLOW_FACTOR * limit) + 2)[0]

    if r["detail"] == "time limit exceeded":
        cpu = cpu_at_max()
        return dict(label=("FAIL", "time limit exceeded") if cpu > SLOW_FACTOR * limit else None, tl=limit, cpu_max=cpu)
    out = nice([sys.executable, "run.py", "--solutions", str(sols), "--rungs", str(r["rung"]), "--oracle-cases", "100",
                "--timing", "off"], cwd=str(bench), timeout=14400)
    b = parse_bench(out.stdout).get(r["rung"])
    if not b:
        return dict(label=None, error=out.stderr[-200:])
    facts = dict(v=b["v"], ev=b["ev"][:160], tl=limit)
    if b["v"].startswith("ORACLE-AGREES"):
        cpu = cpu_at_max()
        return dict(label=("PASS", "all tests passed") if cpu <= PASS_MARGIN * limit else None, cpu_max=cpu, **facts)
    return dict(label=label_bench(b), **facts)


def rerun(ladder: Path, work: Path, limit: int | None = None, ladders: set[str] | None = None) -> bool:
    """Run the candidates again, in order, and append one line per program to rerun.jsonl. With a limit it stops
    after that many programs; False means programs are left. current.json names the program being run."""
    cand = json.load(open(work / "candidates.json"))
    cand = {k: v for k, v in cand.items() if not ladders or k.split("|")[0] in ladders}
    new = 0
    done_path = work / "rerun.jsonl"
    done = {}
    if done_path.exists():
        done = {json.loads(line)["sol"]: json.loads(line) for line in open(done_path)}
    pools = Pools(ladder)
    with open(done_path, "a") as log:
        for prob, by_label in cand.items():
            fails = 0
            for gold in ("FAIL", "PASS"):
                confirmed = 0
                for r in by_label[gold]:
                    if confirmed >= (PER_LABEL if gold == "FAIL" else fails):
                        break
                    res = done.get(r["sol"])
                    if res is None:
                        if limit is not None and new >= limit:
                            return False
                        new += 1
                        entry = dict(sol=r["sol"], problem=prob, stored=[r["gold"], r["detail"]])
                        (work / "current.json").write_text(json.dumps(entry))
                        started = time.monotonic()
                        lang = "cpp17" if r["sol"].endswith(".cpp") else "python3"
                        code, _ = sanitize.clean(Path(r["sol"]).read_text(errors="replace"), lang)
                        with tempfile.TemporaryDirectory(prefix="golden-cr-") as tmp:
                            try:
                                if r["ladder"] == "hard-old":
                                    out = rerun_bench(ladder, r, code, Path(tmp))
                                elif r["ladder"] == "leetcode":
                                    out = rerun_lc(pools, r, code, Path(tmp))
                                else:
                                    out = rerun_cf(pools, r, code, lang, Path(tmp))
                            except (subprocess.SubprocessError, OSError, ValueError, KeyError) as e:
                                out = dict(label=None, error=f"{type(e).__name__}: {e}"[:200])
                        res = dict(entry, rerun=out, seconds=round(time.monotonic() - started, 2),
                                   ran_with=tool_version(lang))
                        log.write(json.dumps(res) + "\n")
                        log.flush()
                        done[r["sol"]] = res
                        print(prob, r["setting"], "| stored", r["detail"], "| rerun", res["rerun"].get("label"),
                              {k: v for k, v in res["rerun"].items() if k in ("cpu_max", "TL", "tl", "error", "exit")},
                              flush=True)
                    confirmed += agrees(res)
                if gold == "FAIL":
                    fails = confirmed
    print("RERUN DONE", flush=True)
    return True


def agrees(res: dict) -> bool:
    """The rerun gives the same label as the stored verdict. A LeetCode FAIL is stored without its kind (the scorer
    reports only a count), so there the kind comes from the rerun."""
    got = res["rerun"].get("label")
    if not got or got[0] != res["stored"][0]:
        return False
    return got[1] == res["stored"][1] or res["problem"].startswith("leetcode|")


# ------------------------------------------------------------------ items
def task_text(ladder: Path, lad: str, tag: str) -> str:
    """The task exactly as the solvers got it: every run of one problem carries the same prompt.txt."""
    files = sorted(glob.glob(f"{ladder}/runs/*/{lad}/{tag}/prompt.txt"))
    texts = {Path(f).read_text() for f in files}
    assert len(texts) == 1, f"{lad}/{tag}: {len(texts)} different task texts"
    return texts.pop()


def local_paths_out(evidence: dict) -> dict:
    """Scorer messages name the program by its path on the scoring host; keep only the file name."""
    return json.loads(re.sub(r"(?:/[\w.\-]+)+/(sol\.(?:cpp|py))", r"\1", json.dumps(evidence)))


def url(lad: str, pid: str) -> str:
    if lad == "leetcode":
        return f"https://leetcode.com/problems/{pid}/"
    contest, index = pid.split("/")
    return f"https://codeforces.com/problemset/problem/{contest}/{index}"


def build(ladder: Path, work: Path) -> None:
    cand = json.load(open(work / "candidates.json"))
    done = {json.loads(line)["sol"]: json.loads(line) for line in open(work / "rerun.jsonl")}
    items, statements, stats = [], {}, dict(rerun=0, agree=0, disagree=[])
    for res in done.values():
        stats["rerun"] += 1
        stats["agree"] += agrees(res)
        if not agrees(res):
            stats["disagree"].append(dict(problem=res["problem"], stored=res["stored"], rerun=res["rerun"].get("label")))
    for prob, by_label in cand.items():
        lad, pid = prob.split("|")
        ok = {g: [r for r in by_label[g] if r["sol"] in done and agrees(done[r["sol"]])][:PER_LABEL] for g in ("PASS", "FAIL")}
        n = min(len(ok["PASS"]), len(ok["FAIL"]))
        if not n:
            continue
        tag = ok["PASS"][0]["tag"]
        text = task_text(ladder, lad, tag)
        platform = "leetcode" if lad == "leetcode" else "codeforces"
        ref = dict(key=f"{platform}:{pid}", platform=platform, problem=pid, url=url(lad, pid), sha256=sha(text),
                   ladder=lad, tag=tag)
        statements[f"{ref['platform']}:{pid}"] = text
        rating = ok["PASS"][0]["rating"]
        common = dict(category="code_review", prompt=None, prompt_ref=ref, criterion="code_review",
                      gold_source="hidden tests", difficulty="close" if rating >= CLOSE_RATING else "clear",
                      rating=rating, source="ladder-" + ref["platform"],
                      licence="solution code: model output; statement not redistributed")
        shown = {}
        for g in ("PASS", "FAIL"):
            for k, r in enumerate(ok[g][:n]):
                lang = "cpp17" if r["sol"].endswith(".cpp") else "python3"
                raw = Path(r["sol"]).read_text(errors="replace")
                code, removed = sanitize.clean(raw, lang)
                rr = done[r["sol"]]["rerun"]
                detail = rr["label"][1]
                meta = dict(language=lang, author=f"{r['model']} (effort {r['effort']})" if r.get("effort") else r["model"],
                            original_sha256=sha(raw), comments_removed=removed, gold_detail=detail,
                            evidence=local_paths_out(dict(stored=r["facts"],
                                                          rerun={k2: v for k2, v in rr.items() if k2 != "label"})))
                shown[(g, k)] = (code, meta)
                items.append(dict(id=f"cr-pt-{lad}-{pid.replace('/', '')}-{g.lower()}{k + 1}", format="pointwise",
                                  **common, answer=code, gold=g, upstream_id=f"{lad}/{pid}/{sha(raw)[:12]}",
                                  shown_sha256=sha(code), **meta))
        for k in range(n):
            (good, gm), (bad, bm) = shown[("PASS", k)], shown[("FAIL", k)]
            first = "A" if h(f"cr-pw|{prob}|{k}") % 2 == 0 else "B"
            a, b = (good, bad) if first == "A" else (bad, good)
            items.append(dict(id=f"cr-pw-{lad}-{pid.replace('/', '')}-{k + 1}", format="pairwise", **common,
                              answer_a=a, answer_b=b, gold=first, language=gm["language"], gold_detail=bm["gold_detail"],
                              shown_sha256=dict(a=sha(a), b=sha(b)),
                              upstream_id=f"{lad}/{pid}/{gm['original_sha256'][:12]}+{bm['original_sha256'][:12]}",
                              authors=dict(passing=gm["author"], failing=bm["author"])))
    items = balance_pairs(items)
    OUT.write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items))
    json.dump(statements, open(work / "statements.json", "w"), indent=0)
    json.dump(stats, open(work / "rerun_agreement.json", "w"), indent=1)
    kinds: dict[str, int] = {}
    for i in items:
        if i["format"] == "pointwise":
            kinds[i["gold_detail"]] = kinds.get(i["gold_detail"], 0) + 1
    print(f"{len(items)} items -> {OUT}; pointwise by verdict {kinds}; rerun agreement {stats['agree']}/{stats['rerun']}")


def balance_pairs(items: list[dict]) -> list[dict]:
    """Gold side A in half of the pairwise items, B in the other half (one more A when the count is odd): the hash
    alone leaves it uneven, so the surplus side is swapped, in hash order."""
    pairs = sorted((i for i in items if i["format"] == "pairwise"), key=lambda i: h(i["id"]))
    want_a = (len(pairs) + 1) // 2
    n_a = sum(1 for i in pairs if i["gold"] == "A")
    side = "A" if n_a > want_a else "B"
    for i in [p for p in pairs if p["gold"] == side][:abs(n_a - want_a)]:
        i["answer_a"], i["answer_b"] = i["answer_b"], i["answer_a"]
        i["shown_sha256"] = dict(a=i["shown_sha256"]["b"], b=i["shown_sha256"]["a"])
        i["gold"] = "B" if side == "A" else "A"
    return items


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("stage", choices=["select", "rerun", "build"])
    ap.add_argument("--ladder", required=True, type=Path, help="folder holding runs/ and repo/ of the model ladder")
    ap.add_argument("--laptop", type=Path, help="earlier 16-rung arms (rungNN.cpp and bench logs)")
    ap.add_argument("--work", required=True, type=Path, help="scratch folder outside the repository")
    ap.add_argument("--limit", type=int, help="rerun: stop after this many programs (exit 4 while programs are left)")
    ap.add_argument("--ladders", help="rerun: only these ladders, comma-separated (easy, hard-new, hard-old, leetcode)")
    a = ap.parse_args(argv)
    a.work.mkdir(parents=True, exist_ok=True)
    if a.stage == "select":
        cand = candidates(inventory(a.ladder, a.laptop))
        json.dump(cand, open(a.work / "candidates.json", "w"), indent=0)
        n = {g: sum(len(v[g]) for v in cand.values()) for g in ("PASS", "FAIL")}
        print(f"{len(cand)} problems with both labels; candidates {n}")
    elif a.stage == "rerun":
        return 0 if rerun(a.ladder, a.work, a.limit, set(a.ladders.split(",")) if a.ladders else None) else 4
    else:
        build(a.ladder, a.work)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
