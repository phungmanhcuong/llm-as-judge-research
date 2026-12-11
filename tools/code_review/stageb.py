"""Stage B: real changes from SWE-bench Verified, reviewed against the issue they claim to fix.

Per task, two changes of the same issue:
  OK  = the human fix that was merged (the task's gold patch);
  BUG = a published model patch that the official evaluation marked as not resolving the issue
        (SWE-agent + Claude 3.5 Sonnet, logs in the public s3://swe-bench-submissions bucket).
Both labels are checked again here: each patch is run with the task's hidden tests by the SWE-bench harness (images
built natively on arm64); the gold patch must resolve the task and the model patch must not.

    python3.11 stageb.py select  --dataset verified.jsonl --out <dir> [--n 60]   # tasks + model patches + reports
    python3.11 stageb.py preds   --out <dir>                                     # prediction files for the harness
    python3.11 stageb.py export  --out <dir>                                     # source trees at the base commit
    python3.11 stageb.py items   --out <dir> --run-id <id>                       # pr.jsonl from the harness reports

The reviewer gets the issue text, the diff and (single mode) the changed files after the patch; agent mode also gets
the source tree at the base commit, without .git (the fix's later history must not be readable). The hidden tests are
never shown.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import subprocess
import sys
import urllib.request
from pathlib import Path

SYSTEM = "20240620_sweagent_claude3.5sonnet"
S3 = "https://swe-bench-submissions.s3.amazonaws.com/verified/" + SYSTEM + "/logs/{iid}/{name}"
REPOS = ("sympy/sympy", "django/django", "pytest-dev/pytest", "psf/requests")
SEED = 20261211


def fetch(url: str) -> bytes | None:
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return r.read()
    except Exception:
        return None


def select(a) -> int:
    sys.path.insert(0, str(Path(a.harness_site)))
    from swebench.harness.constants import USE_X86
    rows = [json.loads(l) for l in open(a.dataset)]
    pool = [r for r in rows if r["repo"] in REPOS and r["instance_id"] not in USE_X86]
    random.Random(SEED).shuffle(pool)
    out = Path(a.out)
    (out / "model").mkdir(parents=True, exist_ok=True)
    kept = []
    for r in pool:
        if len(kept) >= a.n:
            break
        iid = r["instance_id"]
        rep = fetch(S3.format(iid=iid, name="report.json"))
        patch = fetch(S3.format(iid=iid, name="patch.diff"))
        if not rep or not patch or not patch.strip():
            continue
        rep = json.loads(rep).get(iid, {})
        if rep.get("resolved") is not False or not rep.get("patch_successfully_applied"):
            continue   # only patches that applied and still failed the hidden tests
        (out / "model" / f"{iid}.diff").write_bytes(patch)
        kept.append(dict(instance_id=iid, repo=r["repo"], version=r["version"], base_commit=r["base_commit"],
                         problem_statement=r["problem_statement"], gold_patch=r["patch"],
                         model_patch=patch.decode(errors="replace"), official_report=rep))
        print(iid, len(kept), flush=True)
    with open(out / "tasks.jsonl", "w") as f:
        for k in kept:
            f.write(json.dumps(k) + "\n")
    print(len(kept), "tasks from", len(pool), "candidates")
    return 0


def preds(a) -> int:
    out = Path(a.out)
    tasks = [json.loads(l) for l in open(out / "tasks.jsonl")]
    for kind, key in (("gold", "gold_patch"), ("model", "model_patch")):
        with open(out / f"preds_{kind}.jsonl", "w") as f:
            for t in tasks:
                f.write(json.dumps(dict(instance_id=t["instance_id"], model_name_or_path=kind,
                                        model_patch=t[key])) + "\n")
    (out / "ids.txt").write_text(" ".join(t["instance_id"] for t in tasks))
    return 0


def export(a) -> int:
    """repos/<instance>/: `git archive` of the base commit (no .git)."""
    out = Path(a.out)
    mirrors = out / "mirrors"
    mirrors.mkdir(exist_ok=True)
    for t in map(json.loads, open(out / "tasks.jsonl")):
        dst = out / "repos" / t["instance_id"]
        if dst.exists():
            continue
        m = mirrors / t["repo"].replace("/", "__")
        if not m.exists():
            subprocess.run(["git", "clone", "--bare", "--quiet", f"https://github.com/{t['repo']}.git", str(m)], check=True)
        dst.mkdir(parents=True)
        tar = subprocess.run(["git", "--git-dir", str(m), "archive", t["base_commit"]], capture_output=True, check=True)
        subprocess.run(["tar", "-x", "-C", str(dst)], input=tar.stdout, check=True)
        print(t["instance_id"], flush=True)
    return 0


def split_of(key: str) -> str:
    return "dev" if int(hashlib.sha256(f"crv-{key}".encode()).hexdigest(), 16) % 2 == 0 else "heldout"


def report(out: Path, run_id: str, kind: str, iid: str) -> dict | None:
    p = out / "logs" / "run_evaluation" / f"{run_id}-{kind}" / kind / iid / "report.json"
    return json.load(open(p)).get(iid) if p.exists() else None


def changed_files(patch: str) -> list[str]:
    return [l[6:] for l in patch.splitlines() if l.startswith("+++ b/")]


def after_patch(repo: Path, patch: str) -> dict[str, str]:
    """The changed files' content after the patch (applied to a scratch copy of only those files)."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        for f in changed_files(patch):
            src = repo / f
            (d / f).parent.mkdir(parents=True, exist_ok=True)
            if src.exists():
                (d / f).write_text(src.read_text(errors="replace"))
        r = subprocess.run(["git", "apply", "--recount", "--whitespace=nowarn", "-"], input=patch, text=True, cwd=d,
                           capture_output=True)
        if r.returncode:
            return {}   # the reviewer then sees the diff only (counted in items())
        return {f: (d / f).read_text(errors="replace") if (d / f).exists() else "" for f in changed_files(patch)}


def items(a) -> int:
    """pr.jsonl: a change is kept only if our own run agrees with its label (gold resolves, model patch does not)."""
    out = Path(a.out)
    n = dict(kept=0, gold_not_resolved=0, model_resolved=0, missing=0)
    with open(out / "pr.jsonl", "w") as f:
        for t in map(json.loads, open(out / "tasks.jsonl")):
            iid = t["instance_id"]
            g, m = report(out, a.run_id, "gold", iid), report(out, a.run_id, "model", iid)
            if g is None or m is None:
                n["missing"] += 1
                continue
            if not g.get("resolved"):
                n["gold_not_resolved"] += 1
                continue
            if m.get("resolved"):
                n["model_resolved"] += 1
                continue
            repo = out / "repos" / iid
            common = dict(language="python3", task=t["problem_statement"], repo=str(repo), split=split_of(iid),
                          group=iid, ladder="swe", pid=iid)
            for kind, key, gold in (("gold", "gold_patch", "OK"), ("model", "model_patch", "BUG")):
                files = after_patch(repo, t[key])
                n["diff_only"] = n.get("diff_only", 0) + (not files)
                f.write(json.dumps(dict(id=f"{iid}/{kind}", kind="pr", gold=gold, diff=t[key],
                                        files=files, **common)) + "\n")
            n["kept"] += 1
    print(n)
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("stage", choices=["select", "preds", "export", "items"])
    ap.add_argument("--dataset")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--run-id", default="stageb")
    ap.add_argument("--harness-site", default="")
    a = ap.parse_args(argv)
    return dict(select=select, preds=preds, export=export, items=items)[a.stage](a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
