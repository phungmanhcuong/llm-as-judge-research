"""Check Gemini's leads at arXiv: the id resolves, the title matches, and each key number appears in the
abstract or (if not) in the PDF text. Usage: python3 tools/verify.py CHECKS.json OUT.json
CHECKS.json: [{"id": "2306.05685", "title": "MT-Bench", "nums": ["66%", "63%"], "claim": "..."}]"""
import json
import re
import subprocess
import sys
import time
import html
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "sources"
SRC.mkdir(exist_ok=True)


def get(url, path):
    if not path.exists() or path.stat().st_size < 500:
        subprocess.run(["curl", "-sL", "-m", "60", "-A", "Mozilla/5.0", url, "-o", str(path)])
        time.sleep(1.5)
    return path


def norm(s):
    return re.sub(r"\s+", " ", s.replace("−", "-").replace(" ", " "))


checks = json.load(open(sys.argv[1]))
out = []
for c in checks:
    aid = c["id"]
    h = get(f"https://arxiv.org/abs/{aid}", SRC / f"{aid}.html").read_text(errors="ignore")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    s = norm(html.unescape(re.sub(r"<[^>]+>", " ", t)))
    m = re.search(r"Title: (.{0,200}?) Authors?:", s)
    title = m.group(1).strip() if m else None
    ab = re.search(r"Abstract: (.*?) (Comments|Subjects):", s)
    ab = ab.group(1) if ab else ""
    found = {}
    pdftxt = None
    for n in c.get("nums", []):
        if n in ab:
            found[n] = "abstract"
            continue
        if pdftxt is None:
            p = get(f"https://arxiv.org/pdf/{aid}", SRC / f"{aid}.pdf")
            r = subprocess.run(["pdftotext", str(p), "-"], capture_output=True, text=True)
            pdftxt = norm(r.stdout) if r.returncode == 0 else ""
        found[n] = "pdf" if n in pdftxt else "MISSING"
    title_ok = bool(title) and c["title"].lower() in title.lower()
    row = dict(id=aid, claim=c["claim"], title=title, title_ok=title_ok, nums=found,
               status=("NO-SUCH-ID" if not title else "TITLE-MISMATCH" if not title_ok
                       else "OK" if all(v != "MISSING" for v in found.values()) else "NUMBER-MISSING"))
    out.append(row)
    print(f"{row['status']:15} {aid}  {(title or '-')[:70]}  {found}")
json.dump(out, open(sys.argv[2], "w"), indent=1)
