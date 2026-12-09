"""Build report.html from facts.json, draft.md (final guidance) and out/stats.json.
python3 build_report.py"""
import html
import json
import re
from pathlib import Path

D = Path(__file__).resolve().parents[2] / 'reports' / '2026-12-deep-research'
F = json.load(open(D / 'facts.json'))
S = json.load(open(D / 'stats.json'))
e = html.escape


def link_ids(t):
    t = e(t)
    t = re.sub(r'\b([AB]\d{1,2})\b', r'<a class="rid" href="#\1">\1</a>', t)
    t = re.sub(r'arXiv (\d{4}\.\d{5})', r'<a href="https://arxiv.org/abs/\1">arXiv \1</a>', t)
    t = t.replace('(judgment', '(<i>judgment</i>').replace('judgment)', '<i>judgment</i>)')
    return t


secs = {}
cur = None
for line in open(D / 'findings.md'):
    line = line.rstrip('\n')
    if line.startswith('## '):
        cur = line[3:].strip(); secs[cur] = []
    elif re.match(r'^[A-Z]\d+\. ', line) and cur:
        k, t = line.split('. ', 1); secs[cur].append((k, t))


def items(name):
    return ''.join(f'<li><b class="k">{k}</b> {link_ids(t)}</li>' for k, t in secs[name])


def ids_links(s):
    return ', '.join(f'<a href="https://arxiv.org/abs/{x.strip()}">{x.strip()}</a>' if re.match(r'^\d{4}\.\d{5}$', x.strip()) else e(x.strip()) for x in s.split(';'))


def rows(lst):
    return ''.join(f'<tr id="{r[0]}"><td class="k">{r[0]}</td><td>{e(r[1])}</td><td>{e(r[2])}<br><span class="mute">{ids_links(r[3])}</span></td><td class="mute">{e(r[4])}</td></tr>' for r in lst)


rounds = ''.join(
    f'<tr><td>{r["n"]}</td><td>{e(r["job"])}</td><td class="n">{r["answered"]}/4</td><td class="n">{r["plants"]}/4</td><td class="n">{r["leads"]}</td><td>{e(r["note"])}</td></tr>'
    for r in S['rounds'])
rev_err = ''.join(f'<tr><td class="k">{e(a)}</td><td>{e(b)}</td><td>{e(c)}</td></tr>' for a, b, c in S['reviewer_errors'])
my_err = ''.join(f'<li>{e(x)}</li>' for x in S['my_corrections'])
tot_p = sum(r['plants'] for r in S['rounds']); tot_s = sum(r['answered'] for r in S['rounds'])

page = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LLM as a judge, checked</title>
<meta name="claude:search" content="A research report on using language models as judges: what biases are measured, which design techniques help, how judges get gamed inside agent loops, and how to validate one. It gives conclusions, a decision guide, a loop design and an evidence table of verified papers with links, plus a log of four review rounds with planted controls. Styled as a scientific plate.">
<link href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,400;7..72,600&display=swap" rel="stylesheet">
<style>
/* VOICE: clinical research brief, conclusion first, every claim traceable to a row
   IDEA: a scientific plate, guidance on top, evidence table as the appendix it rests on
   PICTURE: the evidence ledger, rows linked from every sentence
   COLOUR and TYPE: white, ink #10131a, carmine for failure, prussian for links; Literata
   LAYOUT: headline + figures, guidance sections, evidence tables, review log, method */
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#0f1217);--ink:light-dark(#10131a,#e8eaf0);--mute:light-dark(#5a606c,#9aa1ad);--rule:light-dark(#dfe2e8,#2a2f39);--car:light-dark(#c1121f,#ff6b74);--pru:light-dark(#0b4f8a,#7ab8f0);--card:light-dark(#f6f7f9,#161a21)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.6 Literata,Georgia,serif;overflow-x:clip}}
.band{{padding:clamp(28px,4vw,56px) max(5vw,16px);max-width:1240px;margin:0 auto}}
h1{{font-size:clamp(30px,4.4vw,48px);line-height:1.07;font-weight:600;text-wrap:balance;margin:0 0 14px;max-width:26ch}}
h2{{font-size:26px;line-height:1.2;font-weight:600;margin:0 0 10px;text-wrap:balance}}
p,li{{max-width:72ch}} .lede{{font-size:18.5px;max-width:66ch}} .mute{{color:var(--mute);font-size:14px}}
a{{color:var(--pru)}} a.rid{{text-decoration:none;border-bottom:1px dotted var(--pru);font-size:.92em}}
nav.scroll{{display:flex;gap:18px;overflow-x:auto;padding:10px max(5vw,16px);border-block:1px solid var(--rule);font-size:15px;white-space:nowrap}}
@media(min-width:900px){{nav.scroll{{position:sticky;top:0;background:var(--bg);z-index:2}}}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:1px;background:var(--rule);border:1px solid var(--rule);margin:22px 0}}
.kpi{{background:var(--bg);padding:16px}} .kpi b{{display:block;font-size:clamp(26px,3vw,34px);line-height:1.1;font-weight:600}} .kpi span{{font-size:14px;color:var(--mute)}}
ol.g{{list-style:none;padding:0;margin:8px 0}} ol.g li{{padding:8px 0;border-bottom:1px solid var(--rule)}} b.k,td.k{{font-variant-numeric:tabular-nums;color:var(--mute);font-weight:600;margin-right:6px;white-space:nowrap}}
table{{border-collapse:collapse;width:100%;font-size:15px;margin-top:12px}} th,td{{text-align:left;vertical-align:top;padding:9px 10px;border-bottom:1px solid var(--rule)}} th{{font-weight:600;font-size:14px;color:var(--mute)}}
td.n{{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}} tr:target{{background:var(--card)}}
.two{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,460px),1fr));gap:32px}}
.scroll{{overflow-x:auto}} html{{scroll-padding-top:72px}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:7em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:6.5em;margin-inline-start:-7em;white-space:normal;color:var(--mute)}}.stack td:empty{{display:none}}}}
</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>
<header class="band">
<p class="mute">Deep research · 9 Dec 2026 · 4 rounds with Gemini Neon High, every finding checked at its paper</p>
<h1>{e(S["headline"])}</h1>
<p class="lede">{e(S["lede"])}</p>
<div class="kpis">
<div class="kpi"><b>{len(F["biases"]) + len(F["techniques"])}</b><span>findings in the evidence table, each checked against its paper</span></div>
<div class="kpi"><b>{S["papers"]}</b><span>arXiv papers opened; {S["fake_ids"]} Gemini citations turned out not to exist</span></div>
<div class="kpi"><b>{tot_p} / {tot_s}</b><span>planted mistakes caught by the Gemini reviewers</span></div>
<div class="kpi"><b>{S["corrections"]}</b><span>corrections to my own sheet and draft that held up at the source</span></div>
</div>
</header>
<nav class="scroll"><a href="#conclusions">Conclusions</a><a href="#guide">Decision guide</a><a href="#loop">Agent loops</a><a href="#verifier">Hybrid verifier</a><a href="#evidence">Evidence</a><a href="#review">Review log</a><a href="#method">Method</a></nav>
<section class="band" id="conclusions"><h2>What the evidence says</h2><ol class="g">{items("Conclusions")}</ol></section>
<section class="band" id="guide"><h2>Which evaluation method for which job</h2><ol class="g">{items("Decision guide")}</ol></section>
<section class="band" id="loop"><div class="two">
<div><h2>Judges inside agent loops</h2><ol class="g">{items("Agent-loop design (generator, critic, judge revising documents or code)")}</ol></div>
<div><h2>What to watch while it runs</h2><ol class="g">{items("Monitoring")}</ol><h2 style="margin-top:28px">Still unknown</h2><ol class="g">{items("Unknown")}</ol></div>
</div></section>
<section class="band" id="verifier"><h2>The chatbot's Hybrid Verifier, corrected</h2>
<p>The design from the earlier Gemini chat (the earlier semantic-collapse test), point by point against the evidence.</p><ol class="g">{items("The chatbot's Hybrid Verifier, corrected")}</ol></section>
<section class="band" id="evidence"><h2>Evidence table: biases and failure modes</h2>
<div class="scroll"><table class="stack"><thead><tr><th>Id</th><th>Finding</th><th>Source</th><th>Checked in</th></tr></thead><tbody>{rows(F["biases"])}</tbody></table></div>
<h2 style="margin-top:36px">Evidence table: techniques, optimization, validation</h2>
<div class="scroll"><table class="stack"><thead><tr><th>Id</th><th>Finding</th><th>Source</th><th>Checked in</th></tr></thead><tbody>{rows(F["techniques"])}</tbody></table></div></section>
<section class="band" id="review"><h2>How the review went</h2>
<p>Each round sent four prompts, two per Gemini account, each with one planted false statement as a control. Gemini's findings were leads: every paper id, title and number was checked at arXiv before it entered the table.</p>
<div class="scroll"><table class="stack"><thead><tr><th>Round</th><th>Job</th><th>Answered</th><th>Plants caught</th><th>Leads checked</th><th>Note</th></tr></thead><tbody>{rounds}</tbody></table></div>
<h2 style="margin-top:28px">Where the reviewers were wrong</h2>
<div class="scroll"><table class="stack"><thead><tr><th>Row</th><th>Reviewer said</th><th>The paper says</th></tr></thead><tbody>{rev_err}</tbody></table></div>
<h2 style="margin-top:28px">Where I was wrong</h2><ul>{my_err}</ul></section>
<section class="band" id="method"><h2>Method</h2><p>{e(S["method"])}</p></section>
</body></html>'''
if __name__ == '__main__':
    (D / 'report.html').write_text(page)
    print('wrote', len(page))
