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
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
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


class CostGuard(Exception):
    """An OpenRouter answer reported a cost above zero: the run stops (free models only)."""


# OpenRouter free models: a judge named "or:<id>:free" is asked through OpenRouter's chat API instead of the CLI.
# Only ":free" ids are accepted; an answer with a cost above zero stops the run. The key comes from the process
# environment (OPENROUTER_API_KEY, from the unit's EnvironmentFile); this module never prints it.
OR_PREFIX = 'or:'
OR_URL = 'https://openrouter.ai/api/v1/chat/completions'
OR_MAX_TOKENS = 32000  # 8000 cut reasoning models off before the verdict (finish "length")
OR_BUSY_TRIES = 8  # per-minute 429 / 5xx waits (20 s doubling to 10 min, ~30 min in all), then an error
OR_DAILY_RE = re.compile(r'per.?day|daily|free-models-per-day', re.I)


OR_EFFORTS = ('minimal', 'low', 'medium', 'high', 'xhigh', 'max')


def split_effort(model):
    """"or:<id>:free@low" -> ("or:<id>:free", "low"); no suffix -> (model, None) = the provider's default effort."""
    if '@' in model:
        base, effort = model.rsplit('@', 1)
        if effort not in OR_EFFORTS:
            raise ValueError(f'{model}: effort must be one of {", ".join(OR_EFFORTS)}')
        return base, effort
    return model, None


def model_id(model):
    """The id the answering model must report: Claude's from MODELS, or the OpenRouter id without "or:" (and
    without an "@effort" suffix)."""
    model = split_effort(model)[0]
    if model.startswith(OR_PREFIX):
        want = model[len(OR_PREFIX):]
        if not want.endswith(':free'):
            raise ValueError(f'{model}: only OpenRouter ":free" models may be asked')
        return want
    return MODELS[model]


def _same_model(asked, answered):
    """OpenRouter reports the model without ":free" (and sometimes with a dated suffix)."""
    base = asked[:-len(':free')]
    return bool(answered) and (answered == asked or re.fullmatch(re.escape(base) + r'(-\d{6,8})?', answered) is not None)


def _until_utc_midnight():
    now = datetime.now(timezone.utc)
    return ((now + timedelta(days=1)).replace(hour=0, minute=2, second=0, microsecond=0) - now).total_seconds()


def _openrouter(want, system, user, timeout, effort=None):
    """One chat call; returns the parsed JSON body. Waits through per-minute 429s and the free daily cap."""
    req_body = {'model': want, 'max_tokens': OR_MAX_TOKENS, 'usage': {'include': True},
                'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}
    if effort:
        req_body['reasoning'] = {'effort': effort}
    body = json.dumps(req_body).encode()
    hdr = {'Authorization': 'Bearer ' + os.environ['OPENROUTER_API_KEY'], 'Content-Type': 'application/json'}
    wait, tries = 20, 0
    while True:
        try:
            req = urllib.request.Request(OR_URL, data=body, headers=hdr)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors='replace')[:400]
            if e.code == 429 and OR_DAILY_RE.search(msg):
                print(f'[openrouter] {want}: daily cap, waiting for 00:02 UTC', file=sys.stderr, flush=True)
                time.sleep(_until_utc_midnight())
                continue
            if e.code in (429, 502, 503, 529) and tries < OR_BUSY_TRIES:
                tries += 1
                print(f'[openrouter] {want}: HTTP {e.code}, wait {wait} s ({tries}/{OR_BUSY_TRIES})', file=sys.stderr,
                      flush=True)
                time.sleep(wait)
                wait = min(wait * 2, 600)
                continue
            return {'error': {'code': e.code, 'message': msg}}


def _call_openrouter(want, system, user, timeout, effort=None):
    t0 = time.time()
    try:
        j = _openrouter(want, system, user, timeout, effort) if effort else _openrouter(want, system, user, timeout)
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as e:
        j = {'error': {'message': f'{type(e).__name__}: {e}'[:200]}}
    if 'error' in j and not j.get('choices'):
        return dict(text='', model_used=[], secs=round(time.time() - t0, 1), ok=False,
                    error=str(j['error'].get('message'))[:200])
    cost = float((j.get('usage') or {}).get('cost') or 0)
    if cost > 0:
        raise CostGuard(f'{want}: cost {cost} > 0')
    choice = (j.get('choices') or [{}])[0]
    msg = choice.get('message') or {}
    text = msg.get('content') or ''
    answered = j.get('model') or ''
    used = [want] if _same_model(want, answered) else ([answered] if answered else [])
    d = dict(text=text, model_used=used, secs=round(time.time() - t0, 1), ok=bool(text and used == [want]),
             provider=j.get('provider'), usage=j.get('usage'))
    if not text:  # why: e.g. finish "length" = the reasoning used up max_tokens
        d['error'] = (f"empty answer (finish {choice.get('finish_reason')}, "
                      f"{(j.get('usage') or {}).get('completion_tokens')} tokens, provider {j.get('provider')})")
    return d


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
    want = model_id(model)
    if model.startswith(OR_PREFIX):
        effort = split_effort(model)[1]
        for attempt in range(3):
            d = _call_openrouter(want, system, user, timeout, effort) if effort else _call_openrouter(want, system, user, timeout)
            with _lock:
                STATS['calls'] += 1
            if d['ok']:
                p.write_text(json.dumps(d))
                return d
            if d['model_used'] and d['model_used'] != [want]:
                with _lock:
                    STATS['mismatch'] += 1
                d['error'] = 'model mismatch'
                return d
            time.sleep(5 * (attempt + 1))
        with _lock:
            STATS['errors'] += 1
        d['error'] = d.get('error') or str(d.get('text'))[:200] or 'empty answer'  # the last attempt's reason
        return d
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
