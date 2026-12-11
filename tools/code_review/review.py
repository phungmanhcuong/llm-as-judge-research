"""Run a code reviewer (a Claude model through Claude Code) on the code-review test sets and log every call.

Tasks (built by tools/code_review/build.py; gold labels come from hidden tests only):
  verify   task statement + whole program -> PASS (correct) or FAIL
  change   task statement + the program before + the diff -> OK (the change keeps it correct) or BUG, with the
           line of the changed program where the bug is
Modes:
  single   one `claude -p` request with no tools: everything the reviewer sees is in the prompt
  agent    `claude -p` with Read, Grep, Glob, Bash, Write and Edit in a scratch folder holding the files; it may compile
           and run the program on inputs it writes. Each call runs in a transient systemd unit: read-only file system
           except the scratch folder, no home folders, private /tmp, memory and task caps. The task's hidden tests
           are never in the folder.
Money: the subscription OAuth token only (read from --token-file, passed as CLAUDE_CODE_OAUTH_TOKEN; ANTHROPIC_API_KEY
and ANTHROPIC_AUTH_TOKEN removed); a call answered by another model than the one asked is logged as an error.

    python3 tools/code_review/review.py --work <dir> --method <methods/x.md> --model claude-sonnet-5-5 \
        --mode single --split dev --out <run.jsonl> [--jobs 4] [--limit N] [--stub PASS|FAIL]
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import getpass
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

CLI = "/mnt/data/ladder50/cli/node_modules/.bin/claude"
AGENT_TOOLS = "Read,Grep,Glob,Bash,Write,Edit"
READ_TOOLS = "Read,Grep,Glob"   # "read" and "exec" arms: same reading tools; "exec" adds only the MCP tool `run`
UNIT = ["ProtectSystem=strict", "ProtectHome=yes", "PrivateTmp=yes", "PrivateDevices=yes", "NoNewPrivileges=yes",
        "MemoryMax=4G", "MemorySwapMax=0", "TasksMax=512", "Nice=5", "RuntimeMaxSec=2400", "LimitCORE=0"]
# agent units reach only the Anthropic API (its published range) and the VPC resolver
NET = ["IPAddressDeny=any", "IPAddressAllow=160.79.104.0/23", "IPAddressAllow=172.31.0.2/32",
       "IPAddressAllow=127.0.0.0/8"]
LIMIT_RE = re.compile(r"usage limit|rate limit|limit reached|resets|overloaded", re.I)
LOCK = threading.Lock()


def split_of(item_key: str) -> str:
    """dev or heldout, fixed by the problem: both changes of one program and every program of one problem share it."""
    return "dev" if int(hashlib.sha256(f"crv-{item_key}".encode()).hexdigest(), 16) % 2 == 0 else "heldout"


def load(work: Path) -> list[dict]:
    """Every review task: verify items and the two changes of each confirmed program."""
    tasks = []
    task_text = {}
    excluded = {i for g in json.load(open(Path(__file__).with_name("excluded.json")))["groups"] for i in g["ids"]}
    for v in map(json.loads, open(work / "verify.jsonl")):
        task_text[(v["ladder"], v["pid"])] = v["task"]
        if v["id"] in excluded:   # label rests on something the reviewer is not shown (excluded.json)
            continue
        tasks.append(dict(id=v["id"], kind="verify", gold=v["gold"], language=v["language"], task=v["task"],
                          program=v["program"], split=split_of(f"{v['ladder']}|{v['pid']}"),
                          group=f"{v['ladder']}|{v['pid']}"))
    for c in map(json.loads, open(work / "changes.jsonl")):
        if not c.get("ok") or c["base_item"] in excluded:   # a change of an excluded program is excluded too
            continue
        common = dict(language=c["language"], task=task_text[(c["ladder"], c["pid"])], base=c["base"],
                      split=split_of(f"{c['ladder']}|{c['pid']}"), group=f"{c['ladder']}|{c['pid']}")
        tasks.append(dict(id=c["base_item"] + "/neutral", kind="change", gold="OK", program=c["neutral"],
                          diff=c["neutral_diff"], bug_line=None, **common))
        tasks.append(dict(id=c["base_item"] + "/bug", kind="change", gold="BUG", program=c["buggy"],
                          diff=c["buggy_diff"], bug_line=c["bug"]["line"], **common))
    if (work / "pr.jsonl").exists():   # Stage B: real repository changes (stageb.py items)
        for r in map(json.loads, open(work / "pr.jsonl")):
            tasks.append(dict(r, program="", bug_line=None))
    return tasks


def fill(template: str, t: dict, mode: str) -> str:
    """The method file has one section per task kind: '## verify' and '## change'. Placeholders: {task}, {program},
    {base}, {diff}, {lang}, {file}. Both modes get the same text; agent mode adds one paragraph about the files in
    in/ and the shell, so the tools are the only difference."""
    part = re.split(r"^## (verify|change|pr)\s*$", template, flags=re.M)
    sections = dict(zip(part[1::2], part[2::2]))
    body = sections[t["kind"]].strip()
    if t["kind"] == "pr":
        return fill_pr(body, t, mode)
    name = "sol.py" if t["language"] == "python3" else "sol.cpp"
    lang = "Python 3" if t["language"] == "python3" else "C++17 (g++ -O2 -std=c++17)"
    fence = "python" if t["language"] == "python3" else "cpp"
    numbered = "\n".join(f"{i:4d}| {s}" for i, s in enumerate(t["program"].split("\n"), 1))
    vals = dict(task=t["task"], program=f"(each line starts with its number and '| ')\n```{fence}\n{numbered}\n```",
                base=f"```{fence}\n{t.get('base', '')}\n```", diff=f"```diff\n{t.get('diff', '')}\n```")
    out = body
    for k, v in dict(vals, lang=lang, file=name).items():
        out = out.replace("{" + k + "}", v)
    if mode == "agent":
        files = f"task.md and {name}" + (f", base_{name} and change.diff" if t["kind"] == "change" else "")
        out += (f"\n\nThe same material is in the read-only folder in/ ({files}). You have a shell: you may compile "
                f"and run the programs on inputs you write (use the current folder for your own files). The hidden "
                f"tests are not available. Compile C++ with: g++ -O2 -std=c++17. Python: python3.11.")
    return out


PR_FILES_MAX = 60_000


def fill_pr(body: str, t: dict, mode: str) -> str:
    """Stage B: {task} = the issue, {diff} = the change, {files} = the changed files after the change (cut at
    PR_FILES_MAX characters in all)."""
    parts, used = [], 0
    for path, text in t["files"].items():
        if used + len(text) > PR_FILES_MAX:
            text = text[:max(0, PR_FILES_MAX - used)] + "\n... (cut)"
        used += len(text)
        parts.append(f"File {path} after the change:\n```python\n{text}\n```")
    out = (body.replace("{task}", t["task"]).replace("{diff}", f"```diff\n{t['diff']}\n```")
           .replace("{files}", "\n\n".join(parts)))
    if mode == "agent":
        out += ("\n\nThe same material is in the read-only folder in/ (issue.md, change.diff), and in/repo/ holds the "
                "repository's source at the commit before the change (no git history). You have a shell: copy the "
                "repository to the current folder, apply the change, and read or run code as you need (no network; "
                "the project's own dependencies may be missing). The hidden tests are not available.")
    elif mode in ("read", "exec"):
        out += ("\n\nThe same material is in the read-only folder in/ (issue.md, change.diff). in/repo/ holds the "
                "repository's source at the commit before the change and in/patched/ the same source with the change "
                "applied (no git history). You can read and search these files. The hidden tests are not available.")
        if mode == "exec":
            out += (" You also have a tool `run` that executes bash commands in a container where /testbed holds the "
                    "repository with the change applied, the project's dependencies are installed, and /base holds the "
                    "unchanged repository (read-only); there is no network. Use it to run the project's existing tests "
                    "or your own scripts and tests, on the changed and on the unchanged code, as you see fit.")
    return out


def parse(text: str) -> dict:
    """The last JSON object in the reply that has a "verdict"."""
    for m in reversed(list(re.finditer(r"\{[^{}]*\"verdict\"[^{}]*\}", text, re.S))):
        try:
            d = json.loads(m.group(0))
        except ValueError:
            continue
        v = str(d.get("verdict", "")).upper()
        if v in ("PASS", "FAIL", "OK", "BUG"):
            line = d.get("line")
            return dict(verdict=v, line=int(line) if isinstance(line, (int, float)) or str(line).isdigit() else None)
    return dict(verdict=None, line=None)


def claude_cmd(a, mcp_config: Path | None) -> list[str]:
    cmd = [a.cli, "-p", "--model", a.model, "--effort", a.effort, "--no-session-persistence", "--strict-mcp-config",
           "--output-format", "stream-json", "--verbose", "--setting-sources", ""]
    if a.mode == "single":
        cmd += ["--tools", ""]
    elif a.mode in ("read", "exec"):
        cmd += ["--tools", READ_TOOLS, "--permission-mode", "bypassPermissions", "--max-turns", str(a.max_turns)]
        if mcp_config:
            cmd += ["--mcp-config", str(mcp_config)]
    else:
        cmd += ["--tools", AGENT_TOOLS, "--permission-mode", "bypassPermissions", "--max-turns", str(a.max_turns)]
    return cmd


def call(a, t: dict, prompt: str, token: str) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    env.update(CLAUDE_CODE_OAUTH_TOKEN=token, CLAUDE_CODE_MAX_OUTPUT_TOKENS="64000", DISABLE_AUTOUPDATER="1")
    for _ in range(96):
        with tempfile.TemporaryDirectory(prefix="crr-", dir=a.scratch) as tmp:
            tmp = Path(tmp)
            box = broker = None
            if a.mode != "single":
                name = "sol.py" if t["language"] == "python3" else "sol.cpp"
                inp = tmp / "in"
                inp.mkdir()
                if t["kind"] == "pr":
                    (inp / "issue.md").write_text(t["task"])
                    (inp / "change.diff").write_text(t["diff"])
                    (inp / "repo").mkdir()
                (inp / "task.md").write_text(t["task"])
                (inp / name).write_text(t["program"])
                if t["kind"] == "change":
                    (inp / f"base_{name}").write_text(t["base"])
                    (inp / "change.diff").write_text(t["diff"])
                mcp = None
                if a.mode in ("read", "exec") and t["kind"] == "pr":   # both arms see the changed tree
                    shutil.copytree(t["repo"], inp / "patched", symlinks=True)
                    ap_ = subprocess.run(["git", "apply", "--recount", "--whitespace=nowarn", "-"], input=t["diff"],
                                         text=True, cwd=inp / "patched", capture_output=True)
                    if ap_.returncode:
                        return dict(error="apply: " + ap_.stderr[-200:], seconds=0)
                if a.mode == "exec":
                    from exec_sandbox import Broker, Sandbox
                    try:
                        box = Sandbox(t["group"], t["repo"], t["diff"], tmp)
                    except Exception as e:  # noqa: BLE001
                        return dict(error=f"sandbox: {e}"[:300], seconds=0)
                    broker = Broker(box, tmp / "run.sock")
                    broker.start()
                    (tmp / "mcp_run.py").write_text((Path(__file__).parent / "mcp_run.py").read_text())
                    mcp = tmp / "mcp.json"
                    mcp.write_text(json.dumps({"mcpServers": {"sandbox": {
                        "command": "/usr/bin/python3", "args": [str(tmp / "mcp_run.py"), str(tmp / "run.sock")]}}}))
                (tmp / ".prompt").write_text(prompt)
                (tmp / ".token").write_text(token)
                os.chmod(tmp / ".token", 0o600)
                inner = ("export CLAUDE_CODE_OAUTH_TOKEN=$(cat .token); rm -f .token; exec "
                         + " ".join(map(sh_quote, claude_cmd(a, mcp))) + " < .prompt")
                cmd = ["sudo", "-n", "systemd-run", "--wait", "--collect", "--pipe", "--quiet",
                       f"--working-directory={tmp}", "--setenv=HOME=" + str(tmp), "--setenv=PATH=/usr/bin:/bin",
                       "--setenv=DISABLE_AUTOUPDATER=1", "--setenv=CLAUDE_CODE_MAX_OUTPUT_TOKENS=64000",
                       *[f"--property={p}" for p in UNIT], f"--property=User={getpass.getuser()}",
                       "--property=TemporaryFileSystem=/mnt/data:ro", f"--property=BindPaths={tmp}",
                       f"--property=BindReadOnlyPaths={cli_root(a.cli)}", f"--property=BindReadOnlyPaths={tmp}/in",
                       *([f"--property=BindReadOnlyPaths={t['repo']}:{tmp}/in/repo"] if t["kind"] == "pr" else []),
                       *[f"--property={p}" for p in NET], "--setenv=CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1",
                       "/bin/bash", "-c", inner]
                run_kw = dict(capture_output=True, text=True, timeout=a.timeout + 60)
            else:
                cmd = claude_cmd(a, None)
                run_kw = dict(input=prompt, capture_output=True, text=True, timeout=a.timeout, env=env, cwd=str(tmp))
            t0 = time.time()
            try:
                r = subprocess.run(cmd, **run_kw)
            except subprocess.TimeoutExpired:
                return dict(error="timeout", seconds=round(time.time() - t0, 1))
            finally:
                if broker:
                    broker.close()
                if box:
                    box.stop()
            secs = round(time.time() - t0, 1)
            run_calls = len(broker.calls) if broker else None
        events = []
        for line in r.stdout.splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                pass
        if a.trace_dir:
            with open(a.trace_dir / (t["id"].replace("/", "__") + ".jsonl"), "w") as f:
                f.write("\n".join(json.dumps(e) for e in events) + "\n")
        d = next((e for e in reversed(events) if e.get("type") == "result"), None)
        if d is None:
            return dict(error="no result event: " + (r.stdout + r.stderr)[-300:], seconds=secs)
        res = d.get("result") or ""
        if d.get("is_error") and LIMIT_RE.search(res):
            print("  usage limit, waiting 15 min:", res[:120], flush=True)
            time.sleep(900)
            continue
        models = list((d.get("modelUsage") or {}).keys())
        u = d.get("usage") or {}
        tools_used = [c.get("name") for e in events if e.get("type") == "assistant"
                      for c in (e.get("message") or {}).get("content") or [] if c.get("type") == "tool_use"]
        out = dict(text=res, seconds=secs, turns=d.get("num_turns"), answered_model=",".join(models),
                   tool_calls=len(tools_used), bash_calls=tools_used.count("Bash"), run_calls=run_calls,
                   in_tokens=(u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                   + (u.get("cache_creation_input_tokens") or 0), out_tokens=u.get("output_tokens"),
                   subtype=d.get("subtype"))
        if d.get("is_error"):
            out["error"] = "is_error: " + (res or str(d.get("subtype")))[:200]
        elif not any(m.split("[")[0] == a.model for m in models):
            out["error"] = f"model mismatch: asked {a.model}, answered {models}"
        return out
    return dict(error="usage limit for 24 h")


def cli_root(cli: str) -> Path:
    """The folder holding the CLI install (its node_modules), mapped read-only into the agent's unit."""
    p = Path(cli).resolve()
    return next(q for q in p.parents if q.name == "node_modules").parent


def sh_quote(s: str) -> str:
    return "'" + s.replace("'", "'\\''") + "'"


MODEL_IDS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}


def repair(path: Path, work: Path) -> int:
    """Re-score records whose only error was an alias failing the model check (asked 'sonnet', answered
    'claude-sonnet-5-5'): the verdict is parsed again from the stored reply. Other records are left as they are."""
    tasks = {t["id"]: t for t in load(work)}
    out, n = [], 0
    for r in map(json.loads, open(path)):
        err = r.get("error") or ""
        if err.startswith("model mismatch: asked ") and r.get("answered_model") == MODEL_IDS.get(r["model"]):
            p = parse(r.get("reply") or "")
            r.update(p, **score_one(tasks[r["id"]], p), error=None, model=MODEL_IDS[r["model"]])
            n += 1
        out.append(json.dumps(r) + "\n")
    path.write_text("".join(out))
    return n


def score_one(t: dict, p: dict) -> dict:
    """correct: the verdict matches gold; located: for a BUG item, the reported line is within 3 of the bug line."""
    v = p["verdict"]
    if t["kind"] == "verify":
        return dict(correct=v == t["gold"] if v in ("PASS", "FAIL") else None, located=None)
    if v not in ("OK", "BUG"):
        return dict(correct=None, located=None)
    if t["kind"] == "pr":
        return dict(correct=v == t["gold"], located=None)
    located = (v == "BUG" and p["line"] is not None and abs(p["line"] - t["bug_line"]) <= 3) if t["gold"] == "BUG" else None
    return dict(correct=v == t["gold"], located=located)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", required=True, type=Path)
    ap.add_argument("--method", required=True, type=Path)
    ap.add_argument("--model", required=True)
    ap.add_argument("--effort", default="high")
    ap.add_argument("--mode", choices=["single", "agent", "read", "exec"], required=True)
    ap.add_argument("--split", choices=["dev", "heldout", "all"], default="dev")
    ap.add_argument("--kinds", default="verify,change")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--max-turns", type=int, default=40)
    ap.add_argument("--token-file", default=os.path.join(os.environ.get("CREDENTIALS_DIRECTORY", "/nonexistent"),
                                                         "oauth"),
                    help="default: the credential 'oauth' given to the unit by tools/code_review/launch.sh")
    ap.add_argument("--cli", default=CLI)
    ap.add_argument("--scratch", default="/mnt/data/code-review-ai/scratch")
    ap.add_argument("--stub", choices=["PASS", "FAIL"], help="control: answer this verdict without calling a model")
    a = ap.parse_args(argv)
    a.model = MODEL_IDS.get(a.model, a.model)   # an alias would fail the per-call model check
    a.trace_dir = a.out.with_suffix(".traces")
    a.trace_dir.mkdir(parents=True, exist_ok=True)
    Path(a.scratch).mkdir(parents=True, exist_ok=True)
    template = a.method.read_text()
    kinds = set(a.kinds.split(","))
    tasks = [t for t in load(a.work) if t["kind"] in kinds and (a.split == "all" or t["split"] == a.split)]
    tasks = tasks[:a.limit] if a.limit else tasks
    done = {json.loads(l)["id"] for l in open(a.out)} if a.out.exists() else set()
    todo = [t for t in tasks if t["id"] not in done]
    token = "" if a.stub else open(a.token_file).read().strip()
    print(f"{len(tasks)} tasks, {len(todo)} to run", flush=True)

    def one(t: dict) -> None:
        prompt = fill(template, t, a.mode)
        if a.stub:
            v = a.stub if t["kind"] == "verify" else ("OK" if a.stub == "PASS" else "BUG")
            r = dict(text=json.dumps(dict(verdict=v, line=1)), seconds=0.0)
        else:
            r = call(a, t, prompt, token)
        p = parse(r.get("text", "")) if not r.get("error") else dict(verdict=None, line=None)
        rec = dict(id=t["id"], kind=t["kind"], split=t["split"], group=t["group"], gold=t["gold"],
                   bug_line=t.get("bug_line"),
                   model=a.model, effort=a.effort, mode=a.mode, method=a.method.name, **p, **score_one(t, p),
                   **{k: r.get(k) for k in ("error", "seconds", "turns", "in_tokens", "out_tokens", "answered_model",
                                            "tool_calls", "bash_calls", "run_calls")},
                   reply=r.get("text", "")[-1500:])
        with LOCK:
            with open(a.out, "a") as f:
                f.write(json.dumps(rec) + "\n")
        print(t["id"], rec["verdict"], rec["correct"], rec.get("error") or "", rec.get("seconds"), flush=True)

    with cf.ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(one, todo))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
