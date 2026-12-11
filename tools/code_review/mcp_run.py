"""Minimal stdio MCP server with one tool, `run`, that forwards a shell command to the exec broker's unix socket.

Standard library only: it runs inside the reviewer's systemd unit, which has no project venv. Usage:
    python3 mcp_run.py /path/to/run.sock
"""
import json
import socket
import sys

SOCK = sys.argv[1]
TOOL = {
    "name": "run",
    "description": ("Run a bash command in the review container. /testbed holds the repository with the change applied "
                    "(dependencies installed, editable install, no git history); /base holds the unchanged repository "
                    "(read-only). No network. Each call starts a new shell in /testbed; files you write under /testbed "
                    "or /tmp persist between calls. Output is cut at 16,000 characters."),
    "inputSchema": {"type": "object", "properties": {
        "command": {"type": "string", "description": "The bash command."},
        "timeout_s": {"type": "integer", "description": "Time limit in seconds (default 120, max 600)."}},
        "required": ["command"]},
}


def call(args: dict) -> dict:
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(SOCK)
    s.sendall((json.dumps({"command": args.get("command", ""), "timeout_s": args.get("timeout_s", 120)}) + "\n").encode())
    buf = b""
    while not buf.endswith(b"\n"):
        chunk = s.recv(65536)
        if not chunk:
            break
        buf += chunk
    s.close()
    r = json.loads(buf)
    return {"content": [{"type": "text", "text": f"exit code {r['exit_code']}\n{r['output']}"}],
            "isError": False}


def reply(mid, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": mid}
    msg.update({"error": error} if error else {"result": result})
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


for line in sys.stdin:
    try:
        m = json.loads(line)
    except ValueError:
        continue
    method, mid = m.get("method"), m.get("id")
    if mid is None:
        continue  # notifications
    if method == "initialize":
        reply(mid, {"protocolVersion": m.get("params", {}).get("protocolVersion", "2024-11-05"),
                    "capabilities": {"tools": {}}, "serverInfo": {"name": "sandbox", "version": "1"}})
    elif method == "tools/list":
        reply(mid, {"tools": [TOOL]})
    elif method == "tools/call":
        p = m.get("params", {})
        if p.get("name") != "run":
            reply(mid, error={"code": -32602, "message": "unknown tool"})
            continue
        try:
            reply(mid, call(p.get("arguments") or {}))
        except Exception as e:  # noqa: BLE001
            reply(mid, {"content": [{"type": "text", "text": f"sandbox error: {e}"}], "isError": True})
    elif method == "ping":
        reply(mid, {})
    else:
        reply(mid, error={"code": -32601, "message": "method not found"})
