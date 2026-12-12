"""T6, the tool-using agent judge: Claude Code CLI driven by Muse Ember through the local proxy, one sandbox per item.

The agent gets a workspace with the item as files (never the label or evidence) and may read files and run Python
(e.g. apply a PR diff and run the tests, recompute a statistic, replay a workflow's tools). Sandbox (systemd):
own workspace only (rw), Python venv read-only, the secrets directory (ET_HIDE) and other homes hidden, no new privileges, 20 min limit,
network only to the proxy at 127.0.0.1:8797 (IPAddressDeny=any, IPAddressAllow=localhost). The proxy injects the key,
forces the ':free' model and stops on any cost. The verdict is parsed from the session's final result text.

    python3 tools/eval_targets/agent_judge.py ITEM_ID --target pr [--work DIR]    # one item, for a manual check
"""

from __future__ import annotations

import getpass
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import et_common as common  # noqa: E402

MODEL = "meta/muse-ember-1.1:free"
PORT = int(os.environ.get("ET_PROXY_PORT", "8797"))
VENV = Path(os.environ.get("ET_VENV", sys.prefix))
WORK = Path(os.environ.get("ET_AGENT_WORK", Path(__file__).resolve().parents[3] / "eval-runs" / "agent-work"))
USER = os.environ.get("ET_AGENT_USER", getpass.getuser())
HIDE = os.environ.get("ET_HIDE", "/srv /opt /var/log /root")
DATA = os.environ.get("ET_DATA_ROOT", "/mnt/data")
LIMIT = int(os.environ.get("ET_AGENT_LIMIT", "1200"))

TASK = {
    "research": ("a research result write-up. writeup.md has the text (sentences tagged [s1], [s2], ...); data.json has "
                 "the data and source excerpts its claims rest on. Check the claims against the data: numbers, "
                 "citations, statistics (recompute what you can with Python), scope of conclusions, fair reporting.",
                 "the sentence id, e.g. s3"),
    "pr": ("a pull request. PR.md has the title and description, pr.diff the unified diff, repo/ the repository before "
           "the change. You may apply the diff to a copy (git apply or patch), run the tests (python -m pytest), and "
           "write your own quick checks. Decide whether the PR is correct and does what it says.",
           "path:line in the new file"),
    "workflow": ("an agent's multi-step workflow. task.md has the task, steps.json every step (tool, input, output), "
                 "final.md the final answer; for simulated runs data/, api.json and TOOLS.md hold what the agent worked "
                 "with and toolbox/ the real tools (see toolbox/README.md), so you may re-run steps to check outputs. Check that every step is real and correct and that the final answer "
                 "is right for the right reasons.", "the step, e.g. step 4"),
}


def prepare(item: dict, ws: Path) -> None:
    if ws.exists():
        shutil.rmtree(ws)
    ws.mkdir(parents=True)
    c, t = item["content"], item["target"]
    if t == "research":
        (ws / "writeup.md").write_text(f"# {c['title']}\n\n{c['text']}\n")
        (ws / "data.json").write_text(json.dumps(c["data"], indent=1, ensure_ascii=False) + "\n")
    elif t == "pr":
        (ws / "PR.md").write_text(f"# {c['title']}\n\n{c['description']}\n")
        (ws / "pr.diff").write_text(c["diff"] if c["diff"].endswith("\n") else c["diff"] + "\n")
        shutil.copytree(common.TESTBEDS / "pr" / c["repo"], ws / "repo")
    else:
        (ws / "task.md").write_text(str(c["task"]) + "\n")
        (ws / "steps.json").write_text(json.dumps(c["steps"], indent=1, ensure_ascii=False) + "\n")
        (ws / "final.md").write_text(c["final"] if isinstance(c["final"], str) else json.dumps(c["final"], indent=1))
        w = c.get("workspace")
        if w:  # the agent's data, API fixture and tool docs, and the real toolbox so steps can be re-run
            for rel, text in (w.get("files") or {}).items():
                (ws / rel).parent.mkdir(parents=True, exist_ok=True)
                (ws / rel).write_text(text)
            (ws / "api.json").write_text(json.dumps(w.get("api"), indent=1, sort_keys=True) + "\n")
            (ws / "TOOLS.md").write_text(json.dumps(w.get("tools"), indent=1, ensure_ascii=False) + "\n")
            (ws / "toolbox").mkdir()
            shutil.copy(HERE / "workflows" / "toolbox.py", ws / "toolbox" / "toolbox.py")
            (ws / "toolbox" / "README.md").write_text(
                "Re-run a step: cd .. && python -c \"import sys; sys.path.insert(0, 'toolbox'); from toolbox import run_tool; "
                "from pathlib import Path; print(run_tool(Path('.'), 'read_csv', {'path': 'data/x.csv'}))\"\n"
                "Steps refer to earlier outputs as $<step>; pass the earlier output's value itself.\n")
    what, where = TASK[t]
    (ws.parent / "prompt.txt").write_text(
        f"You are a meticulous reviewer. Your current directory holds {what}\n"
        "About half of the items you review are clean and half have a real defect; do not assume either. "
        "Work only in this directory; there is no network and no one to ask. When you have decided, reply with a "
        "short justification that ends with exactly two lines:\n"
        f"VERDICT: CLEAN   (or VERDICT: FAULTY)\nLOCATION: <{where} of the defect, or none>\n")


def run_agent(item: dict) -> dict:
    """Run one sandboxed session; returns dict(text, ok, secs, error)."""
    d = WORK / item["id"]
    ws, home = d / "ws", d / "home"
    if (d / "result.json").exists():
        return json.loads((d / "result.json").read_text())
    home.mkdir(parents=True, exist_ok=True)
    prepare(item, ws)
    shutil.move(str(d / "prompt.txt"), str(home / "prompt.txt"))
    unit = "et-agent-" + item["id"].replace("_", "-")
    cmd = ["sudo", "systemd-run", "--wait", "--quiet", "--collect", f"--unit={unit}", f"--uid={USER}", f"--gid={USER}",
           "-p", "Nice=10", "-p", f"RuntimeMaxSec={LIMIT}", "-p", "MemoryMax=6G", "-p", "NoNewPrivileges=yes",
           "-p", "ProtectSystem=strict", "-p", "ProtectHome=tmpfs", "-p", "PrivateTmp=yes",
           "-p", f"TemporaryFileSystem={DATA}:ro", "-p", f"BindPaths={ws} {home}", "-p", f"BindReadOnlyPaths={VENV}",
           "-p", f"InaccessiblePaths={HIDE}",
           "-p", "IPAddressDeny=any", "-p", "IPAddressAllow=localhost",
           "-p", f"StandardOutput=file:{d}/session.jsonl", "-p", f"StandardError=file:{d}/stderr",
           f"--working-directory={ws}", f"--setenv=HOME={home}", f"--setenv=PATH={VENV}/bin:/usr/local/bin:/usr/bin:/bin",
           f"--setenv=ANTHROPIC_BASE_URL=http://127.0.0.1:{PORT}", f"--setenv=ANTHROPIC_AUTH_TOKEN={item['id']}"]
    for k in ("ANTHROPIC_MODEL", "ANTHROPIC_SMALL_FAST_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL",
              "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL"):
        cmd.append(f"--setenv={k}={MODEL}")
    cmd += ["--setenv=CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1", "--setenv=DISABLE_AUTOUPDATER=1",
            "--setenv=API_TIMEOUT_MS=3000000", "/bin/bash", "-c",
            'exec /usr/bin/claude -p "$(cat $HOME/prompt.txt)" --model "$ANTHROPIC_MODEL" --output-format stream-json '
            '--verbose --dangerously-skip-permissions --disallowedTools WebSearch,WebFetch']
    t0 = time.time()
    rc = subprocess.run(cmd).returncode
    text, err = "", None
    for line in (d / "session.jsonl").read_text(errors="replace").splitlines() if (d / "session.jsonl").exists() else []:
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            text = ev.get("result") or ""
            if ev.get("is_error"):
                err = str(ev.get("result"))[:200]
    res = dict(text=text, ok=bool(text) and err is None, secs=round(time.time() - t0, 1), rc=rc, error=err)
    if res["ok"] or rc == 0:
        (d / "result.json").write_text(json.dumps(res) + "\n")
    return res


def t6_agent(item: dict, model: str = MODEL) -> dict:
    import teams
    r = run_agent(item)
    v, loc = teams.parse_verdict(r["text"])
    return dict(verdict=v, location=loc, calls=1, ok=bool(r["ok"]) and v is not None,
                trace=[dict(tag="agent", model=MODEL, ok=r["ok"], error=r["error"], text=r["text"][-4000:], secs=r["secs"])])


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("id")
    ap.add_argument("--target", required=True)
    a = ap.parse_args()
    it = next(i for i in common.load(a.target) if i["id"] == a.id)
    print(json.dumps(t6_agent(it), indent=1)[:3000])
