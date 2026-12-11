#!/usr/bin/env python3
"""Local key-injecting proxy for the tool-agent judge team (T6) with Muse Ember (free id only). Binds 127.0.0.1.
(Copied from the SWE ladder run, swe-muse/tools/proxy.py, unchanged in behaviour.)

Claude Code CLI -> http://127.0.0.1:PORT/v1/messages -> https://openrouter.ai/api/v1/messages
- adds the OpenRouter key (from the unit's environment; the agent's sandbox never holds it)
- sends every request with model MODEL (':free' only) and records the model the CLI asked for
- waits and retries on 429 / 5xx before the reply starts (free-tier limits)
- logs one JSON line per request: rung tag, asked/sent/answered model, provider, usage, cost, stop reason
- money rule: a reply with cost > 0 writes STOP and every later request gets 402
"""
import http.client, json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = "meta/muse-ember-1.1:free"
assert MODEL.endswith(":free")
KEY = os.environ["OPENROUTER_API_KEY"]
PORT = int(sys.argv[1]); LOGDIR = sys.argv[2]
EFFORT = os.environ.get("MUSE_EFFORT", "high")
LOG = os.path.join(LOGDIR, "requests.jsonl"); STOP = os.path.join(LOGDIR, "STOP")
RETRY_STATUS = {429, 500, 502, 503, 504, 520, 522, 524, 529}
MAX_WAIT = 30 * 60
lock = threading.Lock()
first_body_logged = set()


def log(rec):
    with lock:
        with open(LOG, "a") as f:
            f.write(json.dumps(rec) + "\n")


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        self._send(404, {"type": "error", "error": {"type": "not_found_error", "message": "not served"}})

    def do_POST(self):
        n = int(self.headers.get("content-length") or 0)
        raw = self.rfile.read(n)
        tag = (self.headers.get("authorization") or self.headers.get("x-api-key") or "").replace("Bearer ", "")[:40]
        path = self.path.split("?")[0]
        if path != "/v1/messages":
            return self._send(404, {"type": "error", "error": {"type": "not_found_error", "message": "not served"}})
        if os.path.exists(STOP):
            return self._send(402, {"type": "error", "error": {"type": "billing_error", "message": "money rule STOP"}})
        try:
            body = json.loads(raw)
        except Exception:
            return self._send(400, {"type": "error", "error": {"type": "invalid_request_error", "message": "bad json"}})
        asked = body.get("model")
        body["model"] = MODEL
        sent_thinking, sent_oc = body.get("thinking"), body.get("output_config")
        if body.get("tools"):   # money rule: no server-side (possibly billed) tools, only the CLI's own
            body["tools"] = [t for t in body["tools"] if t.get("type") in (None, "custom")]
        if EFFORT:
            body["reasoning"] = {"effort": EFFORT}
        if tag not in first_body_logged:
            first_body_logged.add(tag)
            log({"ts": time.time(), "tag": tag, "event": "first-request-shape", "keys": sorted(body.keys()),
                 "thinking": sent_thinking, "output_config": sent_oc, "max_tokens": body.get("max_tokens"),
                 "n_tools": len(body.get("tools") or []), "stream": body.get("stream"),
                 "beta": self.headers.get("anthropic-beta")})
        data = json.dumps(body).encode()
        hdr = {"Authorization": "Bearer " + KEY, "content-type": "application/json",
               "anthropic-version": self.headers.get("anthropic-version") or "2023-06-01"}
        if self.headers.get("anthropic-beta"):
            hdr["anthropic-beta"] = self.headers["anthropic-beta"]
        t0 = time.time(); tries = 0; waited = 0.0; statuses = []
        while True:
            tries += 1
            try:
                c = http.client.HTTPSConnection("openrouter.ai", timeout=900)
                c.request("POST", "/api/v1/messages", data, hdr)
                r = c.getresponse()
            except Exception as e:
                statuses.append("net:" + type(e).__name__)
                if waited >= MAX_WAIT:
                    log({"ts": time.time(), "tag": tag, "asked": asked, "sent": MODEL, "status": "net-error", "tries": tries,
                         "statuses": statuses, "secs": round(time.time() - t0, 1)})
                    return self._send(529, {"type": "error", "error": {"type": "overloaded_error", "message": "upstream unreachable"}})
                time.sleep(20); waited += 20; continue
            if r.status in RETRY_STATUS and waited < MAX_WAIT:
                err = r.read()[:300].decode("utf-8", "replace"); c.close()
                statuses.append(r.status)
                try:
                    w = float(r.getheader("retry-after") or 0)
                except ValueError:
                    w = 0
                w = min(max(w, min(15 * tries, 120)), 300)
                if tries in (1, 5, 20):
                    log({"ts": time.time(), "tag": tag, "event": "retry", "status": r.status, "try": tries, "wait": w, "body": err})
                time.sleep(w); waited += w; continue
            break
        rec = {"ts": time.time(), "tag": tag, "asked": asked, "sent": MODEL, "status": r.status, "tries": tries,
               "retry_statuses": statuses, "waited": round(waited, 1)}
        ctype = r.getheader("content-type") or "application/json"
        self.send_response(r.status); self.send_header("content-type", ctype)
        self.send_header("connection", "close"); self.end_headers()
        buf = b""; usage = {}; tool_uses = 0
        try:
            while True:
                chunk = r.read1(65536)
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk); self.wfile.flush()
                except Exception:
                    rec["client_gone"] = True
                    break
                buf += chunk
        finally:
            c.close()
        try:
            if "event-stream" in ctype:
                for line in buf.decode("utf-8", "replace").splitlines():
                    if not line.startswith("data:"):
                        continue
                    try:
                        ev = json.loads(line[5:].strip())
                    except Exception:
                        continue
                    t = ev.get("type")
                    if t == "message_start":
                        m = ev.get("message") or {}
                        rec["answered"] = m.get("model"); rec["provider"] = m.get("provider"); rec["id"] = m.get("id")
                        usage.update({k: v for k, v in (m.get("usage") or {}).items() if v is not None})
                    elif t == "message_delta":
                        usage.update({k: v for k, v in (ev.get("usage") or {}).items() if v is not None})
                        rec["stop_reason"] = (ev.get("delta") or {}).get("stop_reason") or rec.get("stop_reason")
                    elif t == "content_block_start" and (ev.get("content_block") or {}).get("type") == "tool_use":
                        tool_uses += 1
                    elif t == "error":
                        rec["stream_error"] = json.dumps(ev.get("error"))[:300]
            else:
                j = json.loads(buf)
                if r.status == 200:
                    rec["answered"] = j.get("model"); rec["provider"] = j.get("provider"); rec["id"] = j.get("id")
                    rec["stop_reason"] = j.get("stop_reason"); usage = j.get("usage") or {}
                    tool_uses = sum(1 for b in j.get("content") or [] if b.get("type") == "tool_use")
                else:
                    rec["error"] = json.dumps(j)[:400]
        except Exception as e:
            rec["parse_error"] = repr(e)[:200]; rec["raw_tail"] = buf[-200:].decode("utf-8", "replace")
        rec.update(in_tokens=usage.get("input_tokens"), out_tokens=usage.get("output_tokens"),
                   cache_read=usage.get("cache_read_input_tokens"),
                   thinking_tokens=(usage.get("output_tokens_details") or {}).get("thinking_tokens"),
                   cost=usage.get("cost"), cost_seen="cost" in usage, tool_uses=tool_uses,
                   secs=round(time.time() - t0, 1))
        if (usage.get("cost") or 0) > 0:
            open(STOP, "w").write("charged call: %s\n" % json.dumps(rec))
        if rec.get("answered") and rec["answered"] != MODEL:
            rec["mismatch"] = True
        log(rec)


if __name__ == "__main__":
    os.makedirs(LOGDIR, exist_ok=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
