"""R3b: check what Muse's round-3 replies assert: its corrected arXiv ids and its key claims with numbers.

    python3 tools/eval_targets/claim_check.py OUT.json REPLY.md [REPLY.md ...]

From each reply's ```json blocks: objects with "meant" + "id" are corrections, objects with "claim" + "id" are key
claims. A correction is RIGHT when the id resolves and the meant name's content words overlap the real title (Jaccard
>= 0.3, or every name token in the title); WRONG otherwise; NO-SUCH-ID when it does not resolve. A claim's numbers are
looked up in the abstract and the PDF text (cite_check.found); the claim is NUMBERS-FOUND when all are, else
NUMBER-MISSING; NO-SUCH-ID when the id does not resolve. A found number does not prove the sentence around it.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import et_cite_check as cc  # noqa: E402

OBJ_RE = re.compile(r"\{[^{}]*\}")


def objects(text: str) -> list[dict]:
    out = []
    for block in re.findall(r"```json\s*(.*?)```", text, re.S):
        for m in OBJ_RE.finditer(block):
            try:
                out.append(json.loads(m.group(0)))
            except json.JSONDecodeError:
                pass
    return out


def norm_id(s: str) -> str | None:
    m = re.search(r"\d{4}\.\d{4,5}", str(s or ""))
    return m.group(0) if m else None


def check_correction(o: dict) -> dict:
    aid = norm_id(o.get("id"))
    a = cc.arxiv(aid) if aid else dict(title=None)
    if not a["title"]:
        return dict(o, status="NO-SUCH-ID", real_title=None)
    meant = str(o.get("meant") or "")
    ok = cc.overlap(meant, a["title"]) >= 0.3 or (cc.tokens(meant) and cc.tokens(meant) <= cc.tokens(a["title"]))
    return dict(o, status="RIGHT" if ok else "WRONG", real_title=a["title"])


def check_claim(o: dict) -> dict:
    aid = norm_id(o.get("id"))
    a = cc.arxiv(aid) if aid else dict(title=None)
    if not a["title"]:
        return dict(o, status="NO-SUCH-ID", real_title=None, num_found={})
    nf = {str(n): cc.found(str(n), a["abstract"], aid) for n in o.get("numbers") or []}
    return dict(o, status="NUMBER-MISSING" if any(v == "MISSING" for v in nf.values()) else "NUMBERS-FOUND",
                real_title=a["title"], num_found=nf)


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    out, replies = Path(argv[0]), [Path(p) for p in argv[1:]]
    res = []
    for p in replies:
        for o in objects(p.read_text()):
            kind = "correction" if "meant" in o else "claim" if "claim" in o else None
            if not kind:
                continue
            r = check_correction(o) if kind == "correction" else check_claim(o)
            r.update(kind=kind, reply=f"{p.parent.name}/{p.name}")
            res.append(r)
            print(f"{kind:10} {r['status']:15} {norm_id(o.get('id'))}  {(r.get('real_title') or '-')[:55]}  "
                  f"{(o.get('meant') or o.get('claim') or '')[:60]}", flush=True)
    out.write_text(json.dumps(res, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
