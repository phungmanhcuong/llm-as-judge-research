"""Execution sandbox for the "exec" review arm (Stage B).

The reviewer (Claude Code) stays in its locked-down systemd unit (no root, network to the model API only). It gets one
extra tool, `run`, from mcp_run.py. That MCP server forwards each command over a unix socket to a Broker thread in the
orchestrator, which runs it with `docker exec` as nobody inside a per-item container:
  - image: the task's SWE-bench instance image (dependencies installed, repo installed in editable mode at /testbed);
  - /testbed: the image's tree with every git-tracked file replaced by our snapshot (base commit + the change),
    no .git, no hidden tests, untracked install artifacts kept, one fixed mtime;
  - /base: the unchanged base tree, read-only; --network none, all capabilities dropped, cpu/memory/pids limits.
The OAuth token never enters the container.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import threading
import uuid
from pathlib import Path

PY_PATH = "/opt/miniconda3/envs/testbed/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
OUT_MAX = 16000


def image_for(iid: str) -> str:
    return f"sweb.eval.arm64.{iid.lower()}:latest"


def docker(*args, timeout=120, input=None):
    return subprocess.run(["sudo", "-n", "docker", *args], capture_output=True, text=True, timeout=timeout, input=input)


def clip(s: str) -> str:
    if len(s) <= OUT_MAX:
        return s
    h = OUT_MAX // 2
    return s[:h] + f"\n... ({len(s) - OUT_MAX} characters cut) ...\n" + s[-h:]


class Sandbox:
    def __init__(self, iid: str, base_repo: str, diff: str, work: Path):
        self.name = "crx-" + uuid.uuid4().hex[:12]
        self.work = work
        (work / "change.diff").write_text(diff)
        r = docker("run", "-d", "--rm", "--init", "--name", self.name, "--label", "crx=1", "--network", "none",
                   "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                   "--tmpfs", "/tmp:rw,exec,size=1g,mode=1777",
                   "-v", f"{base_repo}:/base:ro", "-v", f"{work / 'change.diff'}:/in/change.diff:ro",
                   "--cpus", "1.5", "--memory", "3g", "--memory-swap", "3g", "--pids-limit", "256",
                   "-e", "PYTHONHASHSEED=0", "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", f"PATH={PY_PATH}",
                   "-e", "HOME=/tmp", "-e", "TZ=UTC", "-e", "LC_ALL=C.UTF-8",
                   image_for(iid), "sleep", "infinity")
        if r.returncode:
            raise RuntimeError("docker run: " + r.stderr[-300:])
        # As root (no capabilities): replace the image's git-tracked files with our base snapshot, keep untracked
        # install artifacts (egg-info, generated _version.py), drop .git, apply the change, one fixed mtime.
        rc, out = self.run("cd /testbed && git ls-files -z | xargs -0 rm -f && rm -rf .git "
                           "&& tar -C /base -cf - . | tar -C /testbed -xf - --no-same-owner "
                           "&& git apply --recount --whitespace=nowarn /in/change.diff "
                           "&& find /testbed -name __pycache__ -prune -exec rm -rf {} + && find /testbed -exec touch -h -d @1700000000 {} + "
                           "&& chmod -R a+rwX /testbed "
                           "&& echo APPLIED", 300, user="0:0")
        if "APPLIED" not in out:
            self.stop()
            raise RuntimeError("setup: " + out[-300:])
        self.log = []

    def run(self, cmd: str, timeout: int = 120, user: str = "65534:65534") -> tuple[int, str]:
        timeout = max(1, min(int(timeout), 600))
        try:
            r = docker("exec", "-u", user, "-w", "/testbed", self.name, "timeout", "-k", "5", str(timeout),
                       "bash", "-c", cmd, timeout=timeout + 30)
        except subprocess.TimeoutExpired:
            return 124, "(timed out)"
        return r.returncode, clip(r.stdout + (("\n[stderr]\n" + r.stderr) if r.stderr else ""))

    def stop(self):
        docker("rm", "-f", self.name, timeout=60)


class Broker(threading.Thread):
    """Serves one JSON request per connection on a unix socket: {"command", "timeout_s"} -> {"exit_code", "output"}."""

    def __init__(self, box: Sandbox, path: Path):
        super().__init__(daemon=True)
        self.box, self.path, self.calls = box, path, []
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.bind(str(path))
        os.chmod(path, 0o666)
        self.sock.listen(4)

    def run(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            with conn:
                buf = b""
                while not buf.endswith(b"\n"):
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    buf += chunk
                req = {}
                try:
                    req = json.loads(buf)
                    rc, out = self.box.run(str(req.get("command", "")), int(req.get("timeout_s") or 120))
                except Exception as e:  # noqa: BLE001 - report to the agent, never crash the broker
                    rc, out = 1, f"broker error: {e}"
                self.calls.append(dict(command=str(req.get("command", ""))[:500], exit_code=rc))
                conn.sendall((json.dumps(dict(exit_code=rc, output=out)) + "\n").encode())

    def close(self):
        self.sock.close()
