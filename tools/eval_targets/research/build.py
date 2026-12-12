#!/usr/bin/env python3
"""Build the research-result testbed: 150 short result write-ups with known ground truth (75 clean, 75 with one error).

    python3 tools/eval_targets/research/build.py            # writes reports/2026-12-eval-targets/testbeds/research/
    python3 tools/eval_targets/research/build.py --check    # rebuilds in memory and compares with the files

No model, no network, fixed seed: the output is byte-identical on every run.

What an item is (format: ../et_common.py). content = {title, text, data}: `text` is a write-up of 5-10 sentences tagged
[s1], [s2], ...; `data` is what the sentences rest on. A reader with `content` alone can decide the label, because a
clean text only restates `data` and an error is one sentence that contradicts `data` or goes beyond it.

Three kinds of base (one write-up each; a base gives a clean item, an item with one error, or both as a pair):
  experiment tables (er_tables.py)  rows of this repo's own result files: estimate, 95% interval, p, Holm-adjusted p
  literature notes  (er_lit.py)     3 sources from the two fact sheets checked against the papers, 4-5 cited claims
  actual drafts     (er_actual.py)  real draft rows with the outcome of their real check (source = "actual")

The six errors and where they go (fault_location = that sentence):
  wrong_number            one number in a sentence differs from the data row or source statement
  citation_mismatch       a claim's figures are attached to something its cited statement does not say, or the claim
                          cites another source of the list
  overclaim               the scope sentence (or a claim) widens the population or drops a condition in the data
  no_multiple_comparison  the sentence on multiple testing calls raw p < 0.05 significant where the data's Holm-adjusted
                          p (family size given) is not
  ci_p_inconsistent       a row sentence states an interval and a p that disagree about 0.05 (and differ from the data)
  cherry_picked_subset    the sentence that covers the rest of the table is replaced by a conclusion from the
                          favourable rows only; the data still holds every row
evidence = the base, its source files and keys, and the edit: sentence id, before-text, after-text.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import er_actual  # noqa: E402
import er_lit  # noqa: E402
from er_tables import fnum, fp, load_tables, pe  # noqa: E402

_spec = importlib.util.spec_from_file_location("eval_targets_common", HERE.parent / "et_common.py")
common = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(common)

SEED = 20261211
TARGET = "research"
OUT = common.TESTBEDS / TARGET
# simulated errors per type; with the 6 actual ones (2 wrong_number, 2 citation_mismatch, 2 overclaim) every type has
# 12 or 13 items
EXP_PLAN = [("no_multiple_comparison", 12), ("cherry_picked_subset", 10), ("ci_p_inconsistent", 12), ("overclaim", 8),
            ("wrong_number", 9)]
LIT_PLAN = [("cherry_picked_subset", 2), ("overclaim", 3), ("wrong_number", 2), ("citation_mismatch", 11)]
EXP_PAIRS, LIT_PAIRS, LIT_SWAPS = 27, 12, 3
WORDS = {2: "two", 3: "three"}


def cap(s: str) -> str:
    return s[0].upper() + s[1:]


def join(xs: list[str]) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def tagged(sents: list[str]) -> str:
    return " ".join(f"[s{i}] {s}" for i, s in enumerate(sents, 1))


# ---------------------------------------------------------------------------------------------------------------------
# experiment tables: sentences
# ---------------------------------------------------------------------------------------------------------------------

def row_sentence(t: dict, r: dict, style: int) -> tuple[str, list]:
    d, en = t["d"], t["est_name"]
    est = fnum(r["est"], True, d)
    art = "an" if en[0] in "aeiou" else "a"
    toks = [(est, "est")]
    if t["has_ci"]:
        lo, hi = fnum(r["lo"], False, d), fnum(r["hi"], False, d)
    if t["has_ci"] and t["has_p"]:
        s = [f"{cap(r['label'])}: {en} {est} (95% CI {lo} to {hi}, {pe(r['p'])}).",
             f"For {r['label']}, the {en} was {est}, with a 95% interval from {lo} to {hi} and {pe(r['p'])}.",
             f"{cap(r['label'])} gave {art} {en} of {est} ({pe(r['p'])}; 95% CI {lo} to {hi})."][style]
    elif t["has_p"]:
        up, down = r["extra"]["up"], r["extra"]["down"]
        ups = f"{up} item{'' if up == 1 else 's'} up"
        s = [f"{cap(r['label'])}: {en} {est}, {pe(r['p'])} ({ups}, {down} down).",
             f"For {r['label']}, the {en} was {est} ({ups}, {down} down; {pe(r['p'])}).",
             f"{cap(r['label'])} gave {art} {en} of {est}, with {ups}, {down} down and {pe(r['p'])}."][style]
    else:
        s = [f"{cap(r['label'])}: {en} {est} (95% CI {lo} to {hi}, n={r['n']}).",
             f"For {r['label']}, the {en} was {est}, with a 95% interval from {lo} to {hi} on {r['n']} items.",
             f"{cap(r['label'])} gave {art} {en} of {est} (n={r['n']}; 95% CI {lo} to {hi})."][style]
        toks.append((str(r["n"]), "n"))
    return s, toks


def mult_sentence(t: dict, v: int, bad: bool = False) -> str:
    fam = t["family_text"] or f"the {t['k']} tests of this table"
    raw = sorted((r for r in t["rows"] if r["p"] < 0.05), key=lambda r: r["p"])
    surv = [r for r in raw if r["p_holm"] < 0.05]
    fail = [r for r in raw if r["p_holm"] >= 0.05]
    one = len(raw) == 1
    if bad:
        desc = join([f"{r['label']} ({pe(r['p'])})" for r in raw])
        return [f"Read at the 0.05 level, {desc} {'is' if one else 'are'} significant, which gives {len(raw)} confirmed "
                f"effect{'' if one else 's'} in this table.",
                f"{cap(desc)} {'falls' if one else 'fall'} below 0.05 and we report {'it' if one else 'them'} as "
                f"{'a significant finding' if one else 'significant findings'}, leaving the Holm correction aside as "
                f"too strict for {fam}.",
                f"Each test was read against 0.05 on its own rather than after the Holm correction, and {desc} "
                f"{'passes' if one else 'pass'}: {'this effect is' if one else f'these {len(raw)} effects are'} the "
                f"confirmed result."][v % 3]
    if not raw:
        return [f"No test here has p below 0.05, even before the Holm correction over {fam}.",
                f"None of the p-values is below 0.05, so the Holm correction over {fam} changes nothing."][v % 2]
    fd = [f"{r['label']} (raw {pe(r['p'])}, adjusted {fp(r['p_holm'])})" for r in fail]
    if not fail:
        return (f"After Holm correction over {fam}, {join([r['label'] for r in surv])} "
                f"{'stays' if len(surv) == 1 else 'stay'} below 0.05 (largest adjusted p "
                f"{fp(max(r['p_holm'] for r in surv))}).")
    fd = join(fd[:3]) + (f" and {len(fd) - 3} more" if len(fd) > 3 else "")
    if surv:
        return (f"After Holm correction over {fam}, {join([r['label'] for r in surv])} "
                f"{'stays' if len(surv) == 1 else 'stay'} below 0.05, but {fd} {'does' if len(fail) == 1 else 'do'} not.")
    return f"After Holm correction over {fam}, nothing stays below 0.05: {fd}."


def cover_sentence(t: dict, hl: list, rest: list, v: int, bad: bool = False) -> str:
    noun, m = t["noun"], len(rest)
    if bad:
        ev = "raw p below 0.05" if t["has_p"] else "an interval that excludes zero"
        h = WORDS[len(hl)]
        opts = [f"The rest of the table is not discussed here: the {h} {noun}s above carry the finding, each one with {ev}."]
        if len({r["est"] > 0 for r in hl}) == 1:
            opts += [f"We take these {h} {noun}s as the result: the effect is consistent across the experiment, each "
                     f"one with {ev}.",
                     f"The {h} {noun}s above agree in direction and each has {ev}, so we summarise the experiment as "
                     f"one clear, general effect."]
        return opts[v % len(opts)]
    rs, rn = [r for r in rest if r["sig"]], [r for r in rest if not r["sig"]]
    ls, ln = join([r["label"] for r in rs]) if rs else "", join([r["label"] for r in rn]) if rn else ""
    if t["has_p"] and rn:
        ps = sorted(r["p"] for r in rn)
        why = pe(ps[0]) if len(ps) == 1 else f"p between {fp(ps[0])} and {fp(ps[-1])}"
    else:
        why = "its interval includes zero" if len(rn) == 1 else "each of their intervals includes zero"
    yes1 = "also has raw p below 0.05" if t["has_p"] else "also has an interval that excludes zero"
    yes = "also have raw p below 0.05" if t["has_p"] else "also have intervals that exclude zero"
    if rn and not rs:
        if m == 1:
            return f"The remaining {noun}, {ln}, shows no reliable change ({why})."
        if any(not r["sig"] for r in hl):
            return f"The other {m} {noun}s ({ln}) show no reliable change either: {why}."
        return [f"The other {m} {noun}s ({ln}) show no reliable change: {why}.",
                f"No effect is detectable in the remaining {m} {noun}s, {ln}: {why}."][v % 2]
    if rs and not rn:
        return f"The remaining {noun}, {ls}, {yes1}." if m == 1 else f"The other {m} {noun}s ({ls}) {yes}."
    return (f"Among the other {m} {noun}s, {ls} {yes1 if len(rs) == 1 else yes}, while {ln} "
            f"{'does' if len(rn) == 1 else 'do'} not ({why}).")


SCOPE = [("These numbers describe {pop} only; we make no claim about {broad}.",
          "These numbers describe {broad}, not only {pop}; we make that claim without reservation."),
         ("The result is specific to {pop}: {broad} were not sampled.",
          "The result is not specific to {pop}: it holds for {broad} as well."),
         ("We read this as a statement about {pop}, not about {broad}.",
          "We read this as a statement about {broad}, with {pop} as a fair sample of them."),
         ("Nothing here was measured outside {pop}, so it should not be carried over to {broad}.",
          "Although it was measured on {pop}, the result carries over unchanged to {broad}.")]
SCOPE_NULL = ("Where a row is not distinguishable from zero, that is absence of evidence at this sample size, not proof "
              "that the effect is absent.",
              "Where a row is not distinguishable from zero, that is proof that the effect is absent, not merely "
              "absence of evidence at this sample size.")


def scope_sentence(t: dict, v: int, null: bool, bad: bool = False) -> str:
    pair = SCOPE_NULL if null else SCOPE[v % 4]
    return pair[bad].format(pop=t["pop"], broad=t["broad"])


def render_table(t: dict, fault) -> dict:
    """The clean write-up of a table: sentences with their kind, row and number tokens. Same base -> same text."""
    rng = random.Random(f"{SEED}:render:{t['key']}")
    style, v = rng.randrange(3), rng.randrange(12)
    k = len(t["rows"])
    brief = k >= 5 or (k == 4 and (fault == "cherry_picked_subset" or rng.random() < 0.5))
    null = any(not r["sig"] for r in t["rows"]) and rng.random() < 0.25
    where = rng.choices(["end", "after_setup", "after_rows"], [0.5, 0.3, 0.2])[0]
    sents = [dict(kind="setup", text=t["setup"][0], toks=t["setup"][1])]
    if t["context"]:
        sents.append(dict(kind="context", text=t["context"][0], toks=t["context"][1]))
    shown, hl, rest = t["rows"], None, None
    if brief:
        sig = sorted((r for r in t["rows"] if r["sig"]), key=lambda r: (r["p"] if t["has_p"] else -abs(r["est"])))
        hl = sig[:3 if k >= 6 else 2]
        if len(hl) < 2:
            pad = sorted((r for r in t["rows"] if not r["sig"]), key=lambda r: -abs(r["est"]))
            hl = hl + pad[:2 - len(hl)]
        shown = [r for r in t["rows"] if r in hl]
        rest = [r for r in t["rows"] if r not in hl]
    for r in shown:
        s, toks = row_sentence(t, r, style)
        sents.append(dict(kind="row", text=s, toks=toks, row=r))
    tail = []
    if brief:
        tail.append(dict(kind="cover", text=cover_sentence(t, hl, rest, v), toks=[]))
    if t["has_p"]:
        tail.append(dict(kind="mult", text=mult_sentence(t, v), toks=[]))
    scope = dict(kind="scope", text=scope_sentence(t, v, null), toks=[])
    if where == "after_setup":
        sents = sents[:1] + [scope] + sents[1:] + tail
    elif where == "after_rows":
        sents = sents + [scope] + tail
    else:
        sents = sents + tail + [scope]
    return dict(sents=sents, style=style, v=v, null=null, brief=brief, hl=hl, rest=rest)


def table_data(t: dict) -> dict:
    rows = []
    for r in t["rows"]:
        x = {"row": r["key"], "label": r["label"], "estimate": r["est"]}
        if r["n"] is not None:
            x["n"] = r["n"]
        if t["has_ci"]:
            x["ci95"] = [r["lo"], r["hi"]]
        if t["has_p"]:
            x["p"], x["p_holm"] = r["p"], r["p_holm"]
        x.update(r["extra"])
        rows.append(x)
    data = {"sampled": t["population"], "estimate": t["est_name"], "rows": rows}
    if t["context_data"]:
        data["context"] = t["context_data"]
    if t["has_p"]:
        data["multiple_testing"] = {"tests_in_family": t["k"], "method": "Holm", "familywise_alpha": 0.05,
                                    "rule": "an effect counts as significant only if p_holm < 0.05"}
    else:
        data["rule"] = "an effect counts as reliable only if its 95% interval excludes zero"
    return data


# ---------------------------------------------------------------------------------------------------------------------
# experiment tables: planting one error
# ---------------------------------------------------------------------------------------------------------------------

def _swap_token(text: str, tok: str, new: str):
    pat = re.compile(r"(?<![\d.])" + re.escape(tok) + r"(?!\d|\.\d)")
    return pat.sub(lambda m: new, text) if len(pat.findall(text)) == 1 else None


def _wrong_value(tok: str, kind: str, rng, row=None):
    if kind == "n":
        x = int(tok)
        c = sorted({x + s * max(2, round(x * f)) for s in (1, -1) for f in (0.15, 0.25, 0.4)})
        return str(rng.choice([y for y in c if y > 0 and y != x]))
    dec = len(tok.split(".")[1])
    x = float(tok)
    if kind == "acc":
        c = [x + s for s in (0.03, -0.03, 0.05, -0.05, 0.08, -0.08)]
        c = [f"{y:.{dec}f}" for y in c if y > 0 and (x > 1 or y < 1)]
    else:
        scale = max(abs(x), 0.02)
        c = [x + m * scale for m in (0.2, -0.2, 0.3, -0.3, 0.45, -0.45, 0.6)]
        inside = [y for y in c if row and row["lo"] is not None and row["lo"] < y < row["hi"] and (y > 0) == (x > 0)]
        c = [f"{y:+.{dec}f}" for y in (inside or c) if round(y, dec) != 0]
    return rng.choice([y for y in c if y != tok])


def plant_table(t: dict, base: dict, fault: str, rng) -> dict:
    """One changed sentence: {i (0-based index), after, how}."""
    sents = base["sents"]
    idx = {s["kind"]: i for i, s in enumerate(sents)}
    if fault == "overclaim":
        return dict(i=idx["scope"], after=scope_sentence(t, base["v"], base["null"], bad=True),
                    how="the scope sentence claims more than the sampled population supports"
                    if not base["null"] else "a non-significant row is read as proof of no effect")
    if fault == "no_multiple_comparison":
        return dict(i=idx["mult"], after=mult_sentence(t, base["v"], bad=True),
                    how="raw p < 0.05 reported as significant; p_holm in the data is 0.05 or more for "
                        + join([r["key"] for r in t["rows"] if r["p"] < 0.05 <= r["p_holm"]]))
    if fault == "cherry_picked_subset":
        return dict(i=idx["cover"], after=cover_sentence(t, base["hl"], base["rest"], base["v"], bad=True),
                    how="conclusion from the favourable rows only; left out of the text: "
                        + join([r["key"] for r in base["rest"] if not r["sig"]]))
    rows = [(i, s) for i, s in enumerate(sents) if s["kind"] == "row"]
    if fault == "ci_p_inconsistent":
        i, s = rng.choice(rows)
        r, d = dict(s["row"]), t["d"]
        if r["sig"]:
            if rng.random() < 0.5:
                r["p"] = rng.choice([0.11, 0.19, 0.27, 0.34])
                how = f"p changed to {r['p']} while the interval still excludes zero"
            else:
                side = "lo" if r["est"] > 0 else "hi"
                r[side] = -r[side]
                how = f"interval bound changed to {fnum(r[side], False, d)} so that it includes zero while p stays below 0.05"
        elif r["est"] != 0 and rng.random() < 0.6:
            side = "lo" if r["est"] > 0 else "hi"
            r[side] = round(r["est"] * rng.choice([0.2, 0.3, 0.4]), d) or (10 ** -d) * (1 if r["est"] > 0 else -1)
            how = f"interval bound changed to {fnum(r[side], False, d)} so that it excludes zero while p stays above 0.05"
        else:
            r["p"] = rng.choice([0.012, 0.021, 0.034])
            how = f"p changed to {r['p']} while the interval still includes zero"
        return dict(i=i, after=row_sentence(t, r, base["style"])[0], how=how)
    assert fault == "wrong_number", fault
    cands = [(i, s) for i, s in enumerate(sents) if s["toks"]]
    for _ in range(50):
        i, s = rng.choice(cands)
        tok, kind = rng.choice(s["toks"])
        new = _wrong_value(tok, kind, rng, s.get("row"))
        after = _swap_token(s["text"], tok, new)
        if after:
            return dict(i=i, after=after, how=f"{tok} changed to {new}")
    raise RuntimeError(f"no number to change in {t['key']}")


def eligible(t: dict, fault: str) -> bool:
    if fault == "no_multiple_comparison":
        return t["has_p"] and any(r["p"] < 0.05 <= r["p_holm"] for r in t["rows"])
    if fault == "cherry_picked_subset":  # the rows shown are all favourable; a quarter or more of the table is not
        k, sig = len(t["rows"]), sum(r["sig"] for r in t["rows"])
        return k >= 4 and sig >= 2 and k - sig >= max(1, k / 4)
    if fault == "ci_p_inconsistent":
        return t["has_p"] and t["has_ci"]
    return True


# ---------------------------------------------------------------------------------------------------------------------
# literature notes
# ---------------------------------------------------------------------------------------------------------------------

MARK = re.compile(r"<([^<>]+)>")


def lit_base(g: dict, sources: dict) -> dict:
    order = []
    for c in g["claims"]:
        if c["src"] not in order:
            order.append(c["src"])
    claims = sorted(g["claims"], key=lambda c: order.index(c["src"]))  # claims on one source stay together
    for c in claims:
        for num in MARK.findall(c["text"]):
            assert num in sources[c["src"]]["statement"], (g["key"], num)
    rng = random.Random(f"{SEED}:render:lit/{g['key']}")
    cites = {c["src"]: c["cite"] for c in claims}
    data = {"note": "statement = what the source reports at the place given in `where`, checked against the paper",
            "sources": [dict(cite=cites[s], paper=sources[s]["paper"], arxiv=sources[s]["arxiv"],
                             where=sources[s]["where"], statement=sources[s]["statement"]) for s in order]}
    return dict(claims=claims, closing=rng.choice(er_lit.CLOSINGS), data=data,
                paths=[sources[s]["path"] for s in order])


def lit_sentence(text: str, cite: str) -> str:
    return MARK.sub(r"\1", text).format(c=f"[{cite}]")


def lit_sents(g: dict, base: dict) -> list[str]:
    return [g["topic"]] + [lit_sentence(c["text"], c["cite"]) for c in base["claims"]] + [base["closing"]]


def _wrong_lit_number(num: str, rng) -> str:
    comma, lead = "," in num, num.startswith(".")
    raw = num.replace(",", "")
    if "." in raw:
        dec, x = len(raw.split(".")[1]), float(raw)
        c = [x * (1 + f) for f in (0.08, -0.08, 0.15, -0.15, 0.25, -0.25)]
        c = [f"{y:.{dec}f}" for y in c if y > 0 and (x >= 1 or y < 1) and (x > 100 or y < 100)]
        c = [y[1:] if lead and y.startswith("0.") else y for y in c]
    else:
        x = int(raw)
        c = [x + s for s in (1, -1, 2, -2)] if x < 10 else [round(x * f) for f in (0.7, 0.8, 0.9, 1.1, 1.2, 1.3)]
        c = [f"{y:,}" if comma else str(y) for y in c if y > 0 and (x > 100 or y < 100)]
    return rng.choice([y for y in c if y != num])


def plant_lit(g: dict, base: dict, fault: str, rng, swap: bool = False) -> dict:
    claims = base["claims"]
    if fault == "wrong_number":
        j = rng.choice([j for j, c in enumerate(claims) if MARK.search(c["text"])])
        nums = MARK.findall(claims[j]["text"])
        num = rng.choice([n for n in nums if len(n) >= 3] or nums)
        new = _wrong_lit_number(num, rng)
        text = claims[j]["text"].replace(f"<{num}>", new, 1)
        return dict(i=j + 1, after=lit_sentence(text, claims[j]["cite"]), how=f"{num} changed to {new}")
    if fault == "citation_mismatch" and swap:
        j = rng.randrange(len(claims))
        other = rng.choice(sorted({c["cite"] for c in claims} - {claims[j]["cite"]}))
        return dict(i=j + 1, after=lit_sentence(claims[j]["text"], other),
                    how=f"citation changed from [{claims[j]['cite']}] to [{other}], whose statement is about something else")
    j = rng.choice([j for j, c in enumerate(claims) if fault in c["alt"]])
    return dict(i=j + 1, after=lit_sentence(claims[j]["alt"][fault], claims[j]["cite"]),
                how="hand-written wrong version of the claim (er_lit.py, alt." + fault + ")")


# ---------------------------------------------------------------------------------------------------------------------
# putting the testbed together
# ---------------------------------------------------------------------------------------------------------------------

def _assign(pool: list, plan: list, ok, rng) -> dict:
    """base key -> fault type; scarce types pick first, each base gets at most one error."""
    out = {}
    for fault, n in plan:
        free = sorted(k for k in pool if k not in out and ok(k, fault))
        assert len(free) >= n, (fault, len(free))
        for k in rng.sample(free, n):
            out[k] = fault
    return out


def _pairs(faults: dict, family: dict, total: int, rng) -> set:
    """Which bases with an error also give their clean twin: chosen so each family has as many clean as faulty items."""
    fams = sorted(set(family.values()))
    bad = {f: sorted(k for k in faults if family[k] == f) for f in fams}
    want = {f: min(len(bad[f]), max(0, 2 * len(bad[f]) - sum(1 for k in family if family[k] == f))) for f in fams}
    while sum(want.values()) != total:  # rounding: move one pair at a time in the family with the most room
        step = 1 if sum(want.values()) < total else -1
        room = [f for f in fams if 0 <= want[f] + step <= len(bad[f])]
        f = max(room, key=lambda f: (len(bad[f]) - want[f]) * step)
        want[f] += step
    return {k for f in fams for k in rng.sample(bad[f], want[f])}


def build() -> list[dict]:
    rng = random.Random(SEED)
    items = []

    def add(base_key, family, title, sents, data, paths, fault=None, plant=None, twin=None, extra=None):
        ev = {"base": base_key, "sources": paths}
        ev.update(extra or {})
        if plant:
            before = sents[plant["i"]]
            sents = sents[:plant["i"]] + [plant["after"]] + sents[plant["i"] + 1:]
            assert before != plant["after"], base_key
            ev["edit"] = {"sentence": f"s{plant['i'] + 1}", "before": before, "after": plant["after"], "how": plant["how"]}
        else:
            ev["label_basis"] = "every sentence restates the attached data; nothing was changed"
        assert 5 <= len(sents) <= 10, (base_key, len(sents))
        items.append(dict(source="simulated", label="faulty" if plant else "clean", fault_type=fault,
                          fault_location=ev["edit"]["sentence"] if plant else None,
                          content=dict(title=title, text=tagged(sents), data=data), evidence=ev, family=family,
                          base=base_key, twin=twin))

    # experiment tables
    tables = {t["key"]: t for t in load_tables(ROOT)}
    faults = _assign(sorted(tables), EXP_PLAN, lambda k, f: eligible(tables[k], f), rng)
    paired = _pairs(faults, {k: t["family"] for k, t in tables.items()}, EXP_PAIRS, rng)
    for key in sorted(tables):
        t, fault = tables[key], faults.get(key)
        base = render_table(t, fault)
        sents, data = [s["text"] for s in base["sents"]], table_data(t)
        extra = {"rows_left_out_of_the_table": t["dropped"]} if t["dropped"] else {}
        if fault is None or key in paired:
            add(key, t["family"], t["title"], sents, data, t["sources"], extra=extra)
        if fault:
            plant = plant_table(t, base, fault, random.Random(f"{SEED}:plant:{key}"))
            add(key, t["family"], t["title"], sents, data, t["sources"], fault, plant, twin=key in paired, extra=extra)

    # literature notes
    sources = er_lit.load_sources(ROOT)
    groups = {g["key"]: g for g in er_lit.GROUPS}

    def lit_ok(k, fault):
        claims = groups[k]["claims"]
        return fault in ("wrong_number", "citation_mismatch") or any(fault in c["alt"] for c in claims)

    faults = _assign(sorted(groups), LIT_PLAN, lit_ok, rng)
    cit = sorted(k for k, f in faults.items() if f == "citation_mismatch")
    no_alt = [k for k in cit if not any("citation_mismatch" in c["alt"] for c in groups[k]["claims"])]
    swaps = set(no_alt) | set(rng.sample([k for k in cit if k not in no_alt], max(0, LIT_SWAPS - len(no_alt))))
    paired = set(rng.sample(sorted(faults), LIT_PAIRS))
    for key in sorted(groups):
        g, fault = groups[key], faults.get(key)
        base = lit_base(g, sources)
        sents = lit_sents(g, base)
        if fault is None or key in paired:
            add("lit/" + key, "literature", g["title"], sents, base["data"], base["paths"])
        if fault:
            plant = plant_lit(g, base, fault, random.Random(f"{SEED}:plant:lit/{key}"), swap=key in swaps)
            add("lit/" + key, "literature", g["title"], sents, base["data"], base["paths"], fault, plant,
                twin=key in paired)

    # actual drafts
    for it in er_actual.build(ROOT, common.LEAK_RE):
        items.append(dict(it, base=None, twin=None))

    # ids in a seeded order, so that position in the file says nothing about the label
    rng.shuffle(items)
    clean_id = {}
    for n, it in enumerate(items, 1):
        it["id"] = f"research-{n:03d}"
        if it["label"] == "clean" and it["base"]:
            clean_id[it["base"]] = it["id"]
    out = []
    for it in items:
        out.append(dict(id=it["id"], target=TARGET, source=it["source"], label=it["label"], fault_type=it["fault_type"],
                        fault_location=it["fault_location"], content=it["content"],
                        evidence=dict(it["evidence"], family=it["family"]),
                        pair_id=clean_id[it["base"]] if it["twin"] else None))
    errs = common.validate(TARGET, out)
    assert not errs, errs
    return out


def summary(items: list[dict]) -> dict:
    faulty = [i for i in items if i["label"] == "faulty"]
    mean = lambda xs: round(sum(xs) / len(xs), 1)  # noqa: E731
    return {
        "seed": SEED, "items": len(items), "labels": dict(sorted(Counter(i["label"] for i in items).items())),
        "by_source": {s: dict(sorted(Counter(i["label"] for i in items if i["source"] == s).items()))
                      for s in ("actual", "simulated")},
        "fault_types": {s: dict(sorted(Counter(i["fault_type"] for i in faulty if i["source"] == s).items()))
                        for s in ("actual", "simulated")},
        "by_family": {f: dict(sorted(Counter(i["label"] for i in items if i["evidence"]["family"] == f).items()))
                      for f in sorted({i["evidence"]["family"] for i in items})},
        "pairs": sum(1 for i in items if i["pair_id"]),
        "fault_sentence": dict(sorted(Counter(i["fault_location"] for i in faulty).items())),
        "mean_text_chars": {lab: mean([len(i["content"]["text"]) for i in items if i["label"] == lab])
                            for lab in ("clean", "faulty")},
    }


def dumps(items: list[dict]) -> tuple[str, str]:
    return ("".join(json.dumps(it, sort_keys=True) + "\n" for it in items),
            json.dumps(summary(items), indent=1, sort_keys=True) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="compare a fresh build with the files, write nothing")
    args = ap.parse_args()
    items = build()
    body, summ = dumps(items)
    if args.check:
        same = (OUT / "items.jsonl").read_text() == body and (OUT / "summary.json").read_text() == summ
        print("identical" if same else "DIFFERENT")
        return 0 if same else 1
    common.save(TARGET, items)
    (OUT / "summary.json").write_text(summ)
    print(json.dumps(summary(items), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
