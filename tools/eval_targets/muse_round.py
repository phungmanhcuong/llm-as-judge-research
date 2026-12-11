"""One research round with Muse Ember (free, OpenRouter): send a prompt, save the reply verbatim.

    python3 tools/eval_targets/muse_round.py PROMPT.md OUT_DIR [--model meta/muse-ember-1.1:free] [--sample N]

Writes OUT_DIR/<prompt stem>.reply.md (the answer text) and .meta.json (model asked/answered, provider, usage,
finish reason, seconds, prompt sha256). Goes through tools/verification/judge.py's OpenRouter layer: ':free' ids only,
a reply with a cost above zero stops (CostGuard), busy/daily-cap waits. Nothing in a reply is trusted: rounds R2+
check every cited id and number before it is used. Needs OPENROUTER_API_KEY in the environment (never printed).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "verification"))
import judge  # noqa: E402

SYSTEM = ("You are a careful research assistant. Cite papers only by arXiv id or DOI that you are sure exist; "
          "mark any number or citation you are not sure of with [UNSURE]. Prefer fewer, correct citations to many.")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("prompt", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--model", default="meta/muse-ember-1.1:free")
    ap.add_argument("--system", default=SYSTEM)
    ap.add_argument("--max-tokens", type=int, default=judge.OR_MAX_TOKENS, help="reasoning + answer; 32000 cut R3 short")
    a = ap.parse_args(argv)
    judge.OR_MAX_TOKENS = a.max_tokens
    want = judge.model_id("or:" + a.model)
    user = a.prompt.read_text()
    a.out.mkdir(parents=True, exist_ok=True)
    stem = a.prompt.stem
    for attempt in range(3):
        t0 = time.time()
        j = judge._openrouter(want, a.system, user, timeout=1800)
        if j.get("choices"):
            break
        print(f"attempt {attempt + 1}: {str(j.get('error'))[:200]}", file=sys.stderr, flush=True)
        time.sleep(30)
    else:
        return 2
    cost = float((j.get("usage") or {}).get("cost") or 0)
    if cost > 0:
        raise judge.CostGuard(f"{want}: cost {cost}")
    choice = j["choices"][0]
    text = (choice.get("message") or {}).get("content") or ""
    meta = dict(model_asked=want, model_answered=j.get("model"), same_model=judge._same_model(want, j.get("model") or ""),
                provider=j.get("provider"), usage=j.get("usage"), finish=choice.get("finish_reason"),
                secs=round(time.time() - t0, 1), prompt_sha256=hashlib.sha256(user.encode()).hexdigest(),
                prompt=os.path.relpath(a.prompt.resolve(), Path(__file__).resolve().parents[2]), system=a.system, max_tokens=a.max_tokens)
    (a.out / f"{stem}.reply.md").write_text(text)
    (a.out / f"{stem}.meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(f"{stem}: {len(text)} chars, finish {meta['finish']}, same model {meta['same_model']}, {meta['secs']} s")
    return 0 if text and meta["same_model"] else 3


if __name__ == "__main__":
    sys.exit(main())
