"""Claude-judge call layer for the test host (Python 3.9, stdlib only).

Each call: `claude -p` with no tools, no settings, no MCP, a replaced system prompt, JSON output.
Auth comes from the process environment (systemd EnvironmentFile); this module never reads or prints it.
Every answer is cached by a hash of (model, system, user, sample) so runs resume. The answering model
is read from modelUsage and must match the requested one; mismatches and errors are kept apart
from data. A usage/rate-limit answer raises LimitHit so the run stops instead of logging failures."""
import hashlib
import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path

MODELS = {'haiku': 'claude-haiku-5-5', 'sonnet': 'claude-sonnet-5-5', 'opus': 'claude-opus-5-5'}
CACHE = Path('results/cache')
CACHE.mkdir(parents=True, exist_ok=True)
HOME = str(Path('home').resolve())
# the CLI's limit lines start "You've hit your <session, weekly or model> limit" or "You've reached your"
LIMIT_RE = re.compile(r"rate[ _-]?limit|session limit|usage limit|overloaded|429|you.ve (hit|reached) your"
                      r"|out of usage", re.I)
# a safeguard refusal (the CLI's "... safeguards flagged this message"); the same pattern as domains.REFUSAL_RE
REFUSAL_RE = re.compile(r"safeguards flagged|can.t help with this", re.I)
# E10: a refusal is final, cached as refused and never asked again (off by default: earlier runs are unchanged)
KEEP_REFUSALS = False
_lock = threading.Lock()
STATS = {'calls': 0, 'cached': 0, 'errors': 0, 'mismatch': 0, 'refused': 0}


class LimitHit(Exception):
    pass


def key(model, system, user, sample):
    return hashlib.sha256(json.dumps([model, system, user, sample]).encode()).hexdigest()[:24]


def call(model, system, user, sample=0, timeout=600):
    """Return dict(text, model_used, ok, secs). sample>0 gives an independent cached draw."""
    k = key(model, system, user, sample)
    p = CACHE / f'{k}.json'
    if p.exists():
        d = json.loads(p.read_text())
        if d.get('ok') or (KEEP_REFUSALS and d.get('refused')):
            with _lock:
                STATS['cached'] += 1
            return d
    want = MODELS[model]
    cmd = ['claude', '-p', '--model', want, '--tools', '', '--setting-sources', '', '--strict-mcp-config',
           '--disable-slash-commands', '--no-session-persistence', '--output-format', 'json',
           '--system-prompt', system]
    env = dict(os.environ, HOME=HOME)
    last = None
    for attempt in range(3):
        t0 = time.time()
        try:
            r = subprocess.run(cmd, input=user, capture_output=True, text=True, timeout=timeout, env=env)
            out = r.stdout.strip().splitlines()
            j = json.loads(out[-1]) if out else {}
        except subprocess.TimeoutExpired:
            j = {'is_error': True, 'result': 'timeout'}
        except json.JSONDecodeError:
            j = {'is_error': True, 'result': (r.stdout + r.stderr)[-300:]}
        used = list(j.get('modelUsage', {}).keys())
        text = j.get('result') or ''
        d = dict(text=text, model_used=used, secs=round(time.time() - t0, 1),
                 ok=bool(not j.get('is_error') and used == [want] and text))
        with _lock:
            STATS['calls'] += 1
        if d['ok']:
            p.write_text(json.dumps(d))
            return d
        if j.get('is_error') and LIMIT_RE.search(str(text)):
            raise LimitHit(str(text)[:200])
        if KEEP_REFUSALS and j.get('is_error') and REFUSAL_RE.search(str(text)):
            d.update(ok=False, refused=True, error=str(text)[:200])
            p.write_text(json.dumps(d))
            with _lock:
                STATS['refused'] += 1
            return d
        if used and used != [want]:
            with _lock:
                STATS['mismatch'] += 1
            d['error'] = 'model mismatch'
            return d
        last = d
        time.sleep(5 * (attempt + 1))
    with _lock:
        STATS['errors'] += 1
    last['error'] = str(last.get('text'))[:200]
    return last


VERDICT_RE = re.compile(r'VERDICT:\s*\[?\s*(A|B|TIE|PASS|FAIL)\s*\]?', re.I)
CONF_RE = re.compile(r'CONFIDENCE:\s*(\d{1,3})', re.I)
SCORE_RE = re.compile(r'SCORE:\s*(\d{1,2}(?:\.\d)?)', re.I)


def verdict(text):
    m = VERDICT_RE.findall(text or '')
    return m[-1].upper() if m else None


def confidence(text):
    m = CONF_RE.findall(text or '')
    return min(100, int(m[-1])) if m else None


def score(text):
    m = SCORE_RE.findall(text or '')
    return float(m[-1]) if m else None
