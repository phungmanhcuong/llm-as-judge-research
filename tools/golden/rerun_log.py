"""Run the second run of the code-review programs inside a sandbox and write its log (stdlib only, no model calls).

The second run executes model-written programs. `run` starts `code_review.py rerun --limit 1` once per program, each
time as a transient systemd unit of an unprivileged user: no network, no home folders, a read-only file system
except the work folder, a private /tmp, and a memory, CPU and time cap (SANDBOX below). A program whose unit is
stopped by a cap is logged as "sandbox limit" and gets no label. `write` turns the work folders into the committed
log and its summary.

    python3 tools/golden/code_review.py select --ladder <ladder root> --laptop <older arms> --work <dir>
    python3 tools/golden/rerun_log.py run   --ladder <ladder root> --laptop <older arms> --work <dir> \
        [--ladders easy,leetcode] [--hide <folder>]... [--no-access <folder>]...
        # needs sudo for systemd-run; resumes where it stopped
    python3 tools/golden/rerun_log.py write --ladder <ladder root> --laptop <older arms> --work <dir> [<dir>...]

golden/code_review_rerun.jsonl has one line per program:
  id            <ladder>/<problem>/<first 12 hex of the SHA-256 of the program as written>: the form of upstream_id
                in golden/code_review.jsonl
  item          the pointwise item that shows this program, or null
  program       where the program sits in the ladder's runs
  shown_sha256  the SHA-256 of the text that was run: the program without the comments that are removed
  stored        the label the ladder's scorer gave when the program was written
  ran           what the second run executed
  rerun         the label of the second run, or null
  outcome       "stored label", "opposite label", "other failure kind" or "no definite label"
  reason        why there is no definite label: "samples only", "missing module", "stack limit",
                "time inside the margin", "sandbox limit", "scorer gave no result"
  facts         what the scorer reported
  seconds       wall-clock seconds of the whole second run of this program
  ran_with      the Python that ran the program, or the compiler that built it
"""

from __future__ import annotations

import argparse
import collections
import getpass
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import code_review as cr  # noqa: E402

LOG = cr.ROOT / "golden" / "code_review_rerun.jsonl"
SUMMARY = cr.ROOT / "golden" / "code_review_rerun.summary.json"
# Properties of the unit that runs one program. The work folder is the only writable path.
SANDBOX = ["PrivateNetwork=yes", "ProtectHome=yes", "ProtectSystem=strict", "PrivateTmp=yes", "PrivateDevices=yes",
           "NoNewPrivileges=yes", "CapabilityBoundingSet=", "ProtectKernelTunables=yes", "ProtectControlGroups=yes",
           "RestrictSUIDSGID=yes", "MemoryMax=4G", "MemorySwapMax=0", "CPUQuota=100%",
           "TasksMax=256", "Nice=10", "RuntimeMaxSec=3600", "LimitCORE=0"]
SCRATCH = re.compile(r"(?:/[\w.\-]+)*/golden-cr-\w+/(?:sols/)?")  # the folder a program was run in
OUTCOMES = ("stored label", "opposite label", "other failure kind", "no definite label")
RAN = {"cf": "judge50.py on the official tests with the time limit times 8; a passing program: CPU seconds per test",
       "cf-time": "CPU seconds on up to 5 of the tests stored as too slow",
       "leetcode": "judge_lc.py on the hidden tests; a failing program: the runner once more, per test",
       "bench": "bench run.py: samples and 100 generated cases against the brute-force oracle; a passing program: "
                "CPU seconds at the stated maxima",
       "bench-time": "CPU seconds at the stated maxima"}


# ------------------------------------------------------------------ run
def unit_command(a: argparse.Namespace, python: str) -> list[str]:
    """systemd-run for one program: the sandbox, then the rerun stage limited to one program."""
    read_only = [str(p.resolve()) for p in (cr.ROOT, a.ladder, a.laptop) if p]
    props = [*SANDBOX, f"User={getpass.getuser()}", f"BindPaths={a.work[0].resolve()}",
             *[f"TemporaryFileSystem={Path(h).resolve()}:ro" for h in a.hide],
             *[f"InaccessiblePaths=-{Path(h).resolve()}" for h in a.no_access],
             *[f"BindReadOnlyPaths={p}" for p in read_only]]
    inner = [python, "-I", str(Path(cr.__file__).resolve()), "rerun", "--ladder", str(a.ladder.resolve()),
             "--work", str(a.work[0].resolve()), "--limit", "1"]
    if a.ladders:
        inner += ["--ladders", a.ladders]
    return ["sudo", "-n", "systemd-run", "--wait", "--collect", "--pipe", "--setenv=PATH=/usr/bin:/bin",
            "--setenv=HOME=/tmp", "--setenv=PYTHONDONTWRITEBYTECODE=1", *[f"--property={p}" for p in props], *inner]


def run(a: argparse.Namespace) -> int:
    """One unit per program until the stage reports that none is left."""
    work = a.work[0]
    log = work / "rerun.jsonl"
    while True:
        before = log.read_text().count("\n") if log.exists() else 0
        p = subprocess.run(unit_command(a, a.python), capture_output=True, text=True)
        print(p.stdout.strip() or p.stderr.strip()[-300:], flush=True)
        after = log.read_text().count("\n") if log.exists() else 0
        if p.returncode == 0:
            return 0
        if after == before:  # the unit ended without a line: a cap stopped it, or it could not start
            current = work / "current.json"
            result = re.search(r"result: (\S+)", p.stderr)
            capped = result and result.group(1) in ("timeout", "oom-kill", "signal")
            if not current.exists() or not capped or json.loads(current.read_text())["sol"] in log_sols(log):
                print("the sandbox did not run:", p.stderr.strip()[-600:], file=sys.stderr)
                return 1
            entry = json.loads(current.read_text())
            entry.update(rerun=dict(label=None, error=f"sandbox limit: {result.group(1)}"), seconds=None, ran_with=None)
            with open(log, "a") as f:
                f.write(json.dumps(entry) + "\n")


def log_sols(log: Path) -> set[str]:
    return {json.loads(line)["sol"] for line in log.read_text().splitlines()} if log.exists() else set()


# ------------------------------------------------------------------ write
def classify(res: dict) -> tuple[str, str | None]:
    """(outcome, reason) of one line of rerun.jsonl."""
    got, facts = res["rerun"].get("label"), res["rerun"]
    if cr.agrees(res):
        return "stored label", None
    if got:
        return ("opposite label" if got[0] != res["stored"][0] else "other failure kind"), None
    error = str(facts.get("error", ""))
    if error.startswith("sandbox limit"):
        reason = "sandbox limit"
    elif facts.get("v") == "SAMPLES-PASS":
        reason = "samples only"
    elif facts.get("exit") == -11:
        reason = "stack limit"
    elif "ModuleNotFoundError" in str(facts.get("stderr", "")) or set(facts.get("exceptions", [])) & cr.HOST_EXC:
        reason = "missing module"
    elif facts.get("cpu_max") is not None:
        reason = "time inside the margin"
    else:
        reason = "scorer gave no result"
    return "no definite label", reason


def what_ran(res: dict) -> str:
    lad, timed = res["problem"].split("|")[0], res["stored"][1] == "time limit exceeded"
    if lad == "leetcode":
        return RAN["leetcode"]
    kind = "bench" if lad == "hard-old" else "cf"
    return RAN[kind + "-time" if timed else kind]


def program_path(sol: str, ladder: Path, laptop: Path | None) -> str:
    """The program's place under the ladder's runs, without the folders of the host that ran it."""
    path = Path(sol)
    if laptop and laptop.resolve() in path.parents:
        return "older-arms/" + path.relative_to(laptop.resolve()).as_posix()
    return path.relative_to(ladder.resolve()).as_posix()


def rows(works: list[Path], ladder: Path, laptop: Path | None) -> list[dict]:
    """The log lines of the work folders, in the order of candidates.json."""
    shown = {i["upstream_id"]: i["id"] for i in map(json.loads, cr.OUT.read_text().splitlines())
             if i["format"] == "pointwise"}
    done = {}
    for work in works:
        for line in (work / "rerun.jsonl").read_text().splitlines():
            res = json.loads(line)
            done[res["sol"]] = res
    order = [r["sol"] for by_label in json.loads((works[0] / "candidates.json").read_text()).values()
             for gold in ("FAIL", "PASS") for r in by_label[gold]]
    out = []
    for sol in (s for s in order if s in done):
        res = done[sol]
        lad, pid = res["problem"].split("|")
        raw, lang = Path(sol).read_text(errors="replace"), "cpp17" if sol.endswith(".cpp") else "python3"
        uid = f"{lad}/{pid}/{cr.sha(raw)[:12]}"
        outcome, reason = classify(res)
        facts = {k: v for k, v in res["rerun"].items() if k != "label"}
        facts = json.loads(SCRATCH.sub("", json.dumps(facts)))
        out.append(dict(id=uid, item=shown.get(uid) if outcome == "stored label" else None,
                        program=program_path(sol, ladder, laptop), problem=res["problem"],
                        shown_sha256=cr.sha(cr.sanitize.clean(raw, lang)[0]), language=lang, stored=res["stored"],
                        ran=what_ran(res), rerun=res["rerun"].get("label"), outcome=outcome, reason=reason,
                        facts=facts, seconds=res.get("seconds"), ran_with=res.get("ran_with")))
    return out


def summary(log: list[dict]) -> dict:
    """Counts of the log; tests/test_golden_rerun_log.py computes them again from the committed log."""
    count = collections.Counter(r["outcome"] for r in log)
    reasons = collections.Counter(r["reason"] for r in log if r["reason"])
    return dict(programs=len(log), outcome={o: count.get(o, 0) for o in OUTCOMES},
                no_definite_label=dict(sorted(reasons.items())),
                items_shown=sum(1 for r in log if r["item"]),
                ran_with=sorted({r["ran_with"] for r in log if r["ran_with"]}),
                seconds=round(sum(r["seconds"] or 0 for r in log)), sandbox=SANDBOX,
                command="tools/golden/rerun_log.py run, one transient systemd unit per program")


def write(a: argparse.Namespace) -> int:
    log = rows(a.work, a.ladder, a.laptop)
    LOG.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in log))
    SUMMARY.write_text(json.dumps(summary(log), indent=1) + "\n")
    s = summary(log)
    print(f"{s['programs']} programs -> {LOG.name}; {s['outcome']}; no definite label: {s['no_definite_label']}")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("stage", choices=["run", "write"])
    ap.add_argument("--ladder", required=True, type=Path, help="folder holding runs/ and repo/ of the model ladder")
    ap.add_argument("--laptop", type=Path, help="earlier 16-rung arms (rungNN.cpp and bench logs)")
    ap.add_argument("--work", required=True, type=Path, nargs="+", help="work folder(s) with candidates.json")
    ap.add_argument("--ladders", help="run: only these ladders, comma-separated")
    ap.add_argument("--hide", action="append", default=[], help="run: a folder the unit sees empty, except the "
                    "ladder, the older arms, this repository and the work folder inside it")
    ap.add_argument("--no-access", action="append", default=[], help="run: a folder the unit cannot open "
                    "(secrets outside the home folders)")
    ap.add_argument("--python", default="/usr/bin/python3", help="run: the Python that runs the stage in the unit")
    a = ap.parse_args(argv)
    return run(a) if a.stage == "run" else write(a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
