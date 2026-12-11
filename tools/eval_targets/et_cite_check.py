"""R2 of the Muse research rounds: check every arXiv citation in the replies against arXiv itself.

    python3 tools/eval_targets/et_cite_check.py OUT.json REPLY.md [REPLY.md ...]

For each (reply, line) that cites an arXiv id: the title Muse gave (first *italic* or "quoted" span before the id on
that line), the year, the numbers it attributes (only when the line cites exactly one id; numbers with a decimal
point, a % sign or at least 3 digits, years left out) and whether Muse marked the line [UNSURE]. Then arXiv's abstract
page gives the real title and abstract and, for numbers not in the abstract, the PDF text (pdftotext). Status:
  NO-SUCH-ID      the id does not resolve to a paper
  WRONG-PAPER     the id resolves, but to a paper whose title does not match the cited title (token overlap < 0.5),
                  or, with no title given, none of the name tokens before the id (e.g. "ChatEval", "Du") appears in
                  the real title, authors or abstract start
  OK              title matches (or no title was given and nothing contradicts) and every attributed number is found
  NUMBER-MISSING  title matches but at least one attributed number appears nowhere in the paper's text
A number found in the text does not prove the claim around it: OK means "not contradicted by a mechanical check",
and the report says so. Downloads are cached outside the repo ($ARXIV_CACHE, default ../arxiv-cache) with a 1.5 s pause between requests.
"""

from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(os.environ.get("ARXIV_CACHE") or ROOT.parent / "arxiv-cache")  # outside the repo: papers are not ours
ID_RE = re.compile(r"(?:arXiv[:\s]*|arxiv\.org/(?:abs|pdf)/)?\b(\d{4}\.\d{4,5})(?:v\d+)?\b", re.I)
TITLE_RE = re.compile(r"(?<!\*)\*([^*]{8,200})\*(?!\*)|“([^”]{8,200})”|\"([^\"]{8,200})\"")
NUM_RE = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+\.\d+|\d+)\s?(%?)")
STOP = set("a an the of for and with in on to via from by is are be as at or".split())


def get(url: str, path: Path) -> Path:
    if not path.exists() or path.stat().st_size < 500:
        subprocess.run(["curl", "-sL", "-m", "90", "-A", "Mozilla/5.0 (research citation check)", url, "-o", str(path)])
        time.sleep(1.5)
    return path


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("−", "-").replace(" ", " "))


def tokens(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP}


def overlap(a: str, b: str) -> float:
    """Jaccard overlap of content words (a paraphrased or shortened title stays above 0.5, another paper does not)."""
    ta, tb = tokens(a), tokens(b)
    return len(ta & tb) / max(1, len(ta | tb))


def numbers(line: str) -> list[str]:
    out = []
    for m in NUM_RE.finditer(line):
        n, pct = m.group(1), m.group(2)
        if re.fullmatch(r"(19|20)\d\d", n) or re.fullmatch(r"\d{4}\.\d{4,5}", n):
            continue
        if pct or "." in n or len(n.replace(",", "")) >= 3:
            out.append(n + pct)
    return list(dict.fromkeys(out))


def extract(path: Path) -> list[dict]:
    rows = []
    for k, line in enumerate(path.read_text().splitlines(), 1):
        ids = list(dict.fromkeys(m.group(1) for m in ID_RE.finditer(line)))
        for aid in ids:
            pos = line.find(aid)
            titles = [next(g for g in m.groups() if g) for m in TITLE_RE.finditer(line[:pos])]
            t = titles[-1].strip() if titles else None
            if t and (len(tokens(t)) < 3 or t.endswith(":")):  # an emphasised phrase, not a title
                t = None
            rows.append(dict(reply=path.name, round_dir=path.parent.name, line=k, id=aid,
                             cited_title=t, cited_name=name_before(line, pos),
                             nums=numbers(line.replace(aid, " ")) if len(ids) == 1 else [],
                             unsure="[UNSURE" in line.upper(), text=line.strip()[:600]))
    return rows


GENERIC = set("""for against in on via see cf the and et al arxiv unsure style set dataset benchmark benchmarks bench
in eg e.g. ie also from with using used by of a an to as is are was were dataset data split tasks task gold labels
paper study studies results method methods model models agent agents judge judges llm llms evaluation""".split())


def name_before(line: str, pos: int) -> list[str]:
    """Name tokens just before the id: the words since the last ( | ; or sentence start, cut to 80 chars."""
    parts = re.split(r"[(|;]|\. ", line[max(0, pos - 160):pos])
    for seg in reversed(parts):  # the nearest segment that has a name (a table cell before "| arXiv:" counts)
        seg = re.sub(r"arxiv[:\s]*$", "", seg.strip(), flags=re.I)
        words = [w for w in re.findall(r"[A-Za-z\u03c4$\\][\w$\\-]*", seg)
                 if w.lower().strip("$\\") not in GENERIC and len(w.strip("$\\")) >= 3]
        if words:
            return words[-4:]
    return []


_cache: dict[str, dict] = {}


def arxiv(aid: str) -> dict:
    if aid in _cache:
        return _cache[aid]
    SRC.mkdir(exist_ok=True)
    h = get(f"https://arxiv.org/abs/{aid}", SRC / f"{aid}.html").read_text(errors="ignore")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    s = norm(html.unescape(re.sub(r"<[^>]+>", " ", t)))
    m = re.search(r"Title: (.{0,300}?) Authors?:", s)
    au = re.search(r"Authors?: (.{0,600}?) (View a PDF|Abstract:)", s)
    ab = re.search(r"Abstract: (.*?) (Comments|Subjects):", s)
    _cache[aid] = dict(title=m.group(1).strip() if m else None, abstract=ab.group(1) if ab else "", pdf=None,
                       authors=au.group(1) if au else "")
    return _cache[aid]


def pdf_text(aid: str) -> str:
    a = arxiv(aid)
    if a["pdf"] is None:
        p = get(f"https://arxiv.org/pdf/{aid}", SRC / f"{aid}.pdf")
        r = subprocess.run(["pdftotext", str(p), "-"], capture_output=True, text=True)
        a["pdf"] = norm(r.stdout) if r.returncode == 0 else ""
    return a["pdf"]


def found(n: str, ab: str, aid: str) -> str:
    variants = {n, n.replace(",", ""), n.replace("%", " %"), n.replace("%", "")} if "%" in n else {n, n.replace(",", "")}
    if any(v in ab for v in variants):
        return "abstract"
    txt = pdf_text(aid)
    return "pdf" if any(v in txt for v in variants) else "MISSING"


def check(row: dict) -> dict:
    a = arxiv(row["id"])
    if not a["title"]:
        return dict(row, real_title=None, title_overlap=None, num_found={}, status="NO-SUCH-ID")
    ov = overlap(row["cited_title"], a["title"]) if row["cited_title"] else None
    if ov is not None and ov < 0.5:
        return dict(row, real_title=a["title"], title_overlap=round(ov, 2), num_found={}, status="WRONG-PAPER")
    if ov is None and row.get("cited_name"):
        hay = (a["title"] + " " + a["authors"] + " " + a["abstract"][:400]).lower()
        names = [n.lower().strip("$\\") for n in row["cited_name"]]
        if not any(n in hay or n.replace("-", "") in hay.replace("-", "") for n in names):
            return dict(row, real_title=a["title"], title_overlap=None, num_found={}, status="WRONG-PAPER")
    nf = {n: found(n, a["abstract"], row["id"]) for n in row["nums"]}
    status = "NUMBER-MISSING" if any(v == "MISSING" for v in nf.values()) else "OK"
    return dict(row, real_title=a["title"], title_overlap=None if ov is None else round(ov, 2), num_found=nf, status=status)


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    out, replies = Path(argv[0]), [Path(p) for p in argv[1:]]
    rows = [r for p in replies for r in extract(p)]
    res = []
    for r in rows:
        c = check(r)
        res.append(c)
        print(f"{c['status']:15} {c['id']}  {c['reply']}:{c['line']}  {(c.get('real_title') or '-')[:60]}  "
              f"{ {k: v for k, v in c['num_found'].items() if v == 'MISSING'} or ''}", flush=True)
    out.write_text(json.dumps(res, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
