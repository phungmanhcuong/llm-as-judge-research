"""Actual items for the research testbed: real draft rows whose label comes from a real check.

Two kinds of draft text, both from this repo's own research rounds:
- table rows a chatbot (Gemini) wrote in the judge-vs-fine-tune rounds (reports/2026-12-judge-vs-finetune/gemini/
  r*.neon.md). Every row was then read against the paper; the outcome is the row's `verdict` and `caveat` in
  facts.json. A row is used as clean only when its verdict is SUPPORTED and its cell says nothing beyond the checked
  `result`; a row is used as the error only when the check found it wrong (verdict PARTLY).
- rows of our own fact sheet as it stood in review round 2 (method/gemini-rounds/facts_v2.json). Rows that stayed
  word for word in the final sheet passed rounds 2-4 and the citation check; rows B12 and B14 were found wrong and
  rewritten (reports/2026-12-deep-research/stats.json, my_corrections).
The judge sees the draft rows and the checked statement of each cited source.
"""

from __future__ import annotations

import json
from pathlib import Path

JVF = "reports/2026-12-judge-vs-finetune/facts.json"
GEM = "reports/2026-12-judge-vs-finetune/gemini/r{n}.neon.md"
V2 = "method/gemini-rounds/facts_v2.json"
DR = "reports/2026-12-deep-research/facts.json"
STATS = "reports/2026-12-deep-research/stats.json"

# (round, row id in that reply) -> id in facts.json
FACT_OF = {(1, "A1"): "A1", (1, "A4"): "A4", (1, "A5"): "A5", (1, "B3"): "B3", (1, "B6"): "B6", (1, "A7"): "A7",
           (1, "B7"): "B7", (1, "B8"): "B8", (2, "R1"): "R1", (2, "R2"): "R2", (2, "R12"): "R12", (2, "R10"): "R10",
           (3, "R2"): "C2", (3, "R4"): "C4", (3, "R7"): "C5", (3, "R12"): "A1", (3, "R20"): "C16"}

# passages: rows in the order shown; `bad` marks the row the check found wrong
GEMINI = [
    dict(rows=[(2, "R1"), (2, "R2"), (2, "R10"), (2, "R12"), (3, "R20")], bad=(2, "R10"), fault="wrong_number"),
    dict(rows=[(1, "A1"), (1, "A7"), (1, "A4"), (1, "A5"), (1, "B6")], bad=(1, "A7"), fault="overclaim"),
    dict(rows=[(3, "R2"), (3, "R4"), (3, "R7"), (1, "B8"), (3, "R20")], bad=(1, "B8"), fault="citation_mismatch"),
    dict(rows=[(1, "B3"), (3, "R12"), (3, "R20"), (2, "R2"), (1, "B7")], bad=(1, "B7"), fault="overclaim"),
    dict(rows=[(1, "A1"), (1, "A4"), (1, "A5"), (1, "B3"), (1, "B6")], bad=None, fault=None),
    dict(rows=[(2, "R1"), (2, "R2"), (2, "R12"), (3, "R7"), (3, "R4")], bad=None, fault=None),
    dict(rows=[(3, "R2"), (3, "R4"), (3, "R12"), (3, "R20"), (1, "B3")], bad=None, fault=None),
]
SHEET_BAD = {"B12": "wrong_number", "B14": "citation_mismatch"}


def _gemini_rows(root: Path) -> dict:
    out = {}
    for n in (1, 2, 3):
        path = GEM.format(n=n)
        for ln, line in enumerate((root / path).read_text().splitlines(), 1):
            c = line.split("\t")
            if len(c) == 8 and (n, c[0]) in FACT_OF and (n, c[0]) not in out:
                out[(n, c[0])] = dict(cite=c[2].strip(), cell=c[5].strip(), at=f"{path}:{ln}")
    return out


def build(root: Path, leak_re) -> list[dict]:
    facts = json.loads((root / JVF).read_text())["facts"]
    cells = _gemini_rows(root)
    items = []
    for p in GEMINI:
        sents, sources, ev_rows, edit = [], [], [], None
        for i, key in enumerate(p["rows"], 1):
            row, fid = cells[key], FACT_OF[key]
            f = facts[fid]
            assert f["arxiv"] in row["cite"], (key, fid)
            assert (key == p["bad"]) == (f["verdict"] != "SUPPORTED"), (key, f["verdict"])
            s = f"{row['cite']}: {row['cell']}"
            s += "" if s.endswith(".") else "."
            sents.append(s)
            if not any(x["arxiv"] == f["arxiv"] for x in sources):
                sources.append(dict(arxiv=f["arxiv"], paper=f["paper"], where=f["where"], statement=f["result"]))
            ev_rows.append(dict(sentence=f"s{i}", draft_row=row["at"], check=f"{JVF}#facts.{fid}", verdict=f["verdict"]))
            if key == p["bad"]:
                edit = dict(sentence=f"s{i}", before=f["result"], after=s,
                            found_by=f"read against the paper: {f['verdict']}; {f['caveat']}")
        items.append(dict(
            source="actual", label="faulty" if p["bad"] else "clean", fault_type=p["fault"],
            fault_location=edit["sentence"] if edit else None,
            content=dict(title="Evidence table excerpt: judges and fine-tuning in specialist domains",
                         text=" ".join(f"[s{i}] {s}" for i, s in enumerate(sents, 1)),
                         data=dict(note="statement = what the cited paper reports at the place given in `where`",
                                   sources=sources)),
            evidence=dict(kind="chatbot draft rows, each checked against the paper", rows=ev_rows,
                          **({"edit": edit} if edit else {})),
            family="actual_table"))

    v2 = json.loads((root / V2).read_text())
    fin = json.loads((root / DR).read_text())
    corrections = json.loads((root / STATS).read_text())["my_corrections"]
    rows2 = {r[0]: r for sec in ("biases", "techniques") for r in v2[sec]}
    rowsf = {r[0]: (sec, r) for sec in ("biases", "techniques") for r in fin[sec]}
    same = [k for k in rows2 if k in rowsf and rows2[k][1] == rowsf[k][1][1] and not leak_re.search(rows2[k][1])]
    assert len(same) >= 16, same
    plans = [(same[0:2] + ["B12"] + same[2:4], "B12"), (same[4:7] + ["B14"] + same[7:8], "B14"),
             (same[8:13], None), (same[13:16] + same[0:2], None), ([same[i] for i in (3, 6, 9, 12, 15)], None)]
    for ids, bad in plans:
        sents, sources, ev_rows, edit = [], [], [], None
        for i, rid in enumerate(ids, 1):
            sec, f = rowsf[rid]
            s = f"{rows2[rid][1]} [{rid}]"
            sents.append(s)
            sources.append(dict(ref=rid, paper=f[2], arxiv=f[3], where=f[4], statement=f[1]))
            ev_rows.append(dict(sentence=f"s{i}", draft_row=f"{V2}#{rid}", check=f"{DR}#{sec}.{rid}",
                                verdict="rewritten after review" if rid == bad else "unchanged through review"))
            if rid == bad:
                note = [c for c in corrections if c.startswith(rid + ":")]
                assert note, rid
                edit = dict(sentence=f"s{i}", before=f[1], after=s, found_by=f"{STATS}#my_corrections: {note[0]}")
        items.append(dict(
            source="actual", label="faulty" if bad else "clean", fault_type=SHEET_BAD[bad] if bad else None,
            fault_location=edit["sentence"] if edit else None,
            content=dict(title="Fact sheet excerpt: measured properties of LLM judges",
                         text=" ".join(f"[s{i}] {s}" for i, s in enumerate(sents, 1)),
                         data=dict(note="statement = the checked wording for the source cited in brackets",
                                   sources=sources)),
            evidence=dict(kind="our own draft fact-sheet rows (review round 2) against the final checked sheet",
                          rows=ev_rows, **({"edit": edit} if edit else {})),
            family="actual_sheet"))
    return items
