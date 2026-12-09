"""T1: re-check every row of the deep-research evidence table from scratch (Python 3.9 stdlib + pdftotext).
Fresh downloads only (nothing reused from the deep-research sources folder): arXiv abs page (title, authors, versions) and
the PDF of the latest version. For each row: does every cited id exist, do the named authors appear, and does each
number in the finding occur in the text of one of its papers?
python3 tools/cite_check.py facts.json  -> results/cite_check.json"""
import html
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

F = json.load(open(sys.argv[1]))
S = Path('sources')
S.mkdir(exist_ok=True)
UA = {'User-Agent': 'llj-verify/1.0 (research check)'}


def fetch(url, path):
    if path.exists() and path.stat().st_size > 1000:
        return path.read_bytes()
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                b = r.read()
            path.write_bytes(b)
            time.sleep(3)
            return b
        except Exception as e:
            err = e
            time.sleep(10 * (i + 1))
    return ('ERROR ' + str(err)).encode()


def norm(t):
    t = t.replace('−', '-').replace('–', '-').replace('—', '-').replace(' ', ' ').replace('ﬁ', 'fi')
    return re.sub(r'\s+', ' ', t)


def paper(aid):
    abs_html = fetch(f'https://arxiv.org/abs/{aid}', S / f'{aid}.abs.html').decode('utf-8', 'ignore')
    if abs_html.startswith('ERROR') or 'Article identifier' in abs_html and 'not recognized' in abs_html:
        return None
    title = re.search(r'<meta name="citation_title" content="([^"]+)"', abs_html)
    authors = re.findall(r'<meta name="citation_author" content="([^"]+)"', abs_html)
    pdf = S / f'{aid}.pdf'
    fetch(f'https://arxiv.org/pdf/{aid}', pdf)
    txt = S / f'{aid}.txt'
    if not txt.exists():
        subprocess.run(['pdftotext', '-layout', str(pdf), str(txt)], capture_output=True)
    body = txt.read_text(errors='ignore') if txt.exists() else ''
    abstract = re.search(r'<meta name="citation_abstract" content="([^"]+)"', abs_html)
    return dict(title=html.unescape(title.group(1)) if title else None, authors=[html.unescape(a) for a in authors],
                text=norm(html.unescape(abstract.group(1)) if abstract else '') + ' ' + norm(body), pdf_bytes=pdf.stat().st_size)


NUM = re.compile(r'(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(%?)')
YEARS = {str(y) for y in range(2000, 2031)}


def numbers(finding):
    out = []
    for n, pct in NUM.findall(finding):
        if n in YEARS or (len(n) == 1 and not pct):
            continue  # years and single digits are too common to test
        out.append(n + pct)
    return sorted(set(out), key=out.index)


def found(n, text):
    base = n.rstrip('%')
    forms = {base, base.replace(',', ''), base.replace(',', ' ')}
    if '.' in base:
        forms.add(base.rstrip('0').rstrip('.') if base.rstrip('0') != base else base)
        if base.startswith('0.'):
            forms.add(base[1:])
        try:  # 0.94 may be printed as 94% or 94.0
            v = float(base)
            if v < 1:
                forms.add(f'{v * 100:g}')
        except ValueError:
            pass
    else:
        try:
            v = int(base.replace(',', ''))
            if v <= 100 and n.endswith('%'):
                forms.add(f'0.{v:02d}')
        except ValueError:
            pass
    for f in forms:
        if re.search(r'(?<![\d.])' + re.escape(f) + r'(?![\d])', text):
            return f
    return None


papers = {}
rows = []
for r in F['biases'] + F['techniques']:
    rid, finding, auth, ids = r[0], r[1], r[2], [x.strip() for x in r[3].split(';')]
    ids = [x for x in ids if re.match(r'^\d{4}\.\d{5}$', x)]
    res = dict(id=rid, ids=ids, missing_ids=[], authors_missing=[], numbers={}, titles={})
    texts = []
    for a in ids:
        if a not in papers:
            papers[a] = paper(a)
            print(rid, a, 'ok' if papers[a] else 'NO SUCH ID', flush=True)
        p = papers[a]
        if not p:
            res['missing_ids'].append(a)
            continue
        res['titles'][a] = p['title']
        texts.append(p['text'])
        surnames = ' '.join(p['authors']).lower()
    alltxt = ' '.join(texts)
    allauth = ' '.join(' '.join(papers[a]['authors']) for a in ids if papers.get(a)).lower()
    for name in re.findall(r"[A-Z][a-zA-Z'\-]+", auth):
        if name.lower() not in ('et', 'al', 'and') and name.lower() not in allauth:
            res['authors_missing'].append(name)
    for n in numbers(finding):
        res['numbers'][n] = found(n, alltxt)
    rows.append(res)

json.dump(dict(rows=rows, papers={a: dict(title=p['title'], authors=p['authors'], pdf_bytes=p['pdf_bytes'], chars=len(p['text']))
                                  if p else None for a, p in papers.items()}), open('results/cite_check.json', 'w'), indent=1)
tot = sum(len(r['numbers']) for r in rows)
miss = [(r['id'], n) for r in rows for n, v in r['numbers'].items() if not v]
print('rows', len(rows), 'papers', len(papers), 'no-such-id', sum(1 for p in papers.values() if not p),
      'numbers', tot, 'not found', len(miss))
print('missing numbers:', miss)
print('authors not on arXiv page:', [(r['id'], r['authors_missing']) for r in rows if r['authors_missing']])
