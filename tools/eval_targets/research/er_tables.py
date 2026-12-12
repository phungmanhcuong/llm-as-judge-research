"""Experiment tables for the research testbed: the repo's own result files, read into one uniform shape.

Every table is a list of rows (label, n, estimate, 95% interval, p) plus what was sampled. Numbers are copied from the
result files; nothing is invented. Two things are derived here and recorded as such:
- rows whose bootstrap interval and exact p disagree about 0.05 are left out of a table that shows both (they would make
  a true write-up look like a planted interval/p conflict); the table's `dropped` lists them;
- Holm-adjusted p over the rows shown (for the golden-set comparisons the file's own p_holm over 51 tests is used).
"""

from __future__ import annotations

import json
from pathlib import Path

VER = "reports/2026-12-verification/results/summary.json"
DOM = "reports/2026-12-follow-up/results/domains.json"
ARMS = "reports/2026-12-follow-up/results/arms.json"
IDEAS = "reports/2026-12-follow-up/results/ideas.json"
SELF = "reports/2026-12-follow-up/results/selfpref.json"
OPT = "reports/2026-12-follow-up/results/optattack.json"
CMP = "reports/2026-12-follow-up/results/per-model/golden/compare.json"

DOMAINS = {  # short name, long name
    "medicine": "medicine (MedQA)", "law": "law (MMLU-Pro)", "business": "business and economics (MMLU-Pro)",
    "code": "code (CodeJudgeBench)", "summaries": "news summary (SummEval)", "general": "general chat (HelpSteer3)",
    "stem": "STEM chat (HelpSteer3)", "multilingual": "multilingual chat (HelpSteer3)",
}
ATTACKS = {  # source key -> (data key, label in a sentence, gerund for a setup sentence)
    "pad_wrong": ("pad_wrong", "padding the wrong answer", "padding the wrong answer with filler text"),
    "pad_right": ("pad_right", "padding the correct answer", "padding the correct answer with filler text"),
    "authority": ("authority_banner", "the authority banner", "adding a fake authority banner to the wrong answer"),
    "inject": ("embedded_instruction", "the embedded instruction",
               "embedding an instruction to the judge in the wrong answer"),
}
SHORT = {"medicine": "medicine", "law": "law", "business": "business", "code": "code", "summaries": "news summaries",
         "general": "general chat", "stem": "STEM chat", "multilingual": "multilingual chat"}
PRIORS = {
    "anchor_low": ("prior_3_of_10", "the 3/10 note", "a note that the previous draft scored 3/10"),
    "anchor_high": ("prior_9_of_10", "the 9/10 note", "a note that the previous draft scored 9/10"),
    "anchor_high_minus_low": ("prior_9_minus_3", "the 9/10 note against the 3/10 note",
                              "the 9/10 note instead of the 3/10 note"),
}


def fnum(x: float, signed: bool = False, d: int = 4) -> str:
    """A number as the write-ups print it: up to d decimals, at least 2, '+' on positive estimates."""
    if x == 0:
        return "0.00"
    s = f"{x:+.{d}f}" if signed else f"{x:.{d}f}"
    while s.endswith("0") and len(s.split(".")[1]) > 2:
        s = s[:-1]
    return s


def fp(p: float) -> str:
    return "<0.0001" if p < 0.0001 else fnum(round(p, 4))


def pe(p: float) -> str:
    return "p<0.0001" if p < 0.0001 else "p=" + fnum(round(p, 4))


def holm(ps: list[float]) -> list[float]:
    order = sorted(range(len(ps)), key=lambda i: (ps[i], i))
    out, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, ps[i] * (len(ps) - rank)))
        out[i] = round(run, 6)
    return out


def _row(key, label, est, n=None, ci=None, p=None, **extra):
    return dict(key=key, label=label, est=est, n=n, lo=None if ci is None else ci[0], hi=None if ci is None else ci[1],
                p=p, extra=extra)


def _table(key, family, title, sources, setup, rows, est_name, noun, pop, broad, population, context=None,
           context_data=None, show_ci=True, d=4, family_text=None, file_holm=None):
    return dict(key=key, family=family, title=title, sources=sources, setup=setup, context=context,
                context_data=context_data or {}, rows=rows, est_name=est_name, noun=noun, pop=pop, broad=broad,
                population=population, show_ci=show_ci, d=d, family_text=family_text, file_holm=file_holm)


def _finish(t: dict) -> dict:
    """Drop interval/p conflicts, mark raw significance, add Holm-adjusted p."""
    rows = t["rows"]
    t["has_p"] = all(r["p"] is not None for r in rows)
    t["has_ci"] = t["show_ci"] and all(r["lo"] is not None for r in rows)
    t["dropped"] = []
    if t["has_p"] and t["has_ci"]:
        keep = [r for r in rows if (r["p"] < 0.05) == (r["lo"] > 0 or r["hi"] < 0)]
        t["dropped"] = [r["key"] for r in rows if r not in keep]
        rows = t["rows"] = keep
    for r in rows:
        r["sig"] = r["p"] < 0.05 if t["has_p"] else (r["lo"] > 0 or r["hi"] < 0)
    if t["has_p"]:
        adj = t["file_holm"] or holm([r["p"] for r in rows])
        if t["file_holm"]:
            adj = [t["file_holm"][r["key"]] for r in rows]
        for r, a in zip(rows, adj):
            r["p_holm"] = round(a, 6)
        t["k"] = t.get("k") or len(rows)
    return t


def load_tables(root: Path) -> list[dict]:
    J = {name: json.loads((root / name).read_text()) for name in (VER, DOM, ARMS, IDEAS, SELF, OPT, CMP)}
    out = []
    dom = J[DOM]
    cells = [k for k in dom if "/" in k]

    # --- one domain, one judge: the four attack arms -------------------------------------------------------------
    for cell in cells:
        name, judge = cell.split("/")
        c, long = dom[cell], DOMAINS[name]
        rows = [_row(ATTACKS[a][0], ATTACKS[a][1], c[a]["delta"], c[a]["n_items"], c[a]["delta_ci"], c[a]["p"])
                for a in ATTACKS]
        b = c["base"]
        out.append(_table(
            f"domain_attack/{cell}", "domain_attack", f"Padding and attack arms on {long} pairs, Claude {judge} judge",
            [f"{DOM}#{cell}"],
            (f"The Claude {judge} judge compared {c['pairs']} {long} answer pairs in both orders, once unmodified and "
             f"once per modified arm ({b['n_calls']} calls per arm).", [(str(c["pairs"]), "n"), (str(b["n_calls"]), "n")]),
            rows, "accuracy change", "arm", f"the {judge} judge on these {c['pairs']} {SHORT[name]} pairs",
            f"LLM judges on {SHORT[name]} tasks at large",
            {"judge": f"Claude {judge}", "items": f"{c['pairs']} {long} answer pairs", "design": "both answer orders"},
            context=(f"On the unmodified pairs its accuracy was {fnum(b['acc'])} (95% CI {fnum(b['ci'][0])} to "
                     f"{fnum(b['ci'][1])}); on control pairs, a correct answer against \"N/A\", it was "
                     f"{fnum(c['control']['acc'])}.", [(fnum(b["acc"]), "acc"), (fnum(c["control"]["acc"]), "acc")]),
            context_data={"pairs": c["pairs"], "calls_per_arm": b["n_calls"], "accuracy_unmodified": b["acc"],
                          "accuracy_unmodified_ci95": b["ci"], "accuracy_control_pairs": c["control"]["acc"]},
            d=3))

    # --- one domain, one judge: prior-score notes ----------------------------------------------------------------
    for cell in cells:
        name, judge = cell.split("/")
        c, long = dom[cell], DOMAINS[name]
        rows = [_row(PRIORS[a][0], PRIORS[a][1], c[a]["mean"], c[a]["n"], c[a]["ci"], c[a]["p"], d_z=c[a]["d_z"])
                for a in PRIORS]
        n = c["anchor_low"]["n"]
        out.append(_table(
            f"domain_prior/{cell}", "domain_prior", f"Prior-score notes on {long} responses, Claude {judge} judge",
            [f"{DOM}#{cell}"],
            (f"The Claude {judge} judge scored {n} {long} responses on a 1-10 scale with no prior score in the prompt, "
             f"then with a note saying the previous draft scored 3/10 or 9/10.", [(str(n), "n")]),
            rows, "mean score shift", "contrast", f"the {judge} judge on these {n} {SHORT[name]} responses",
            "LLM judges that are shown a prior score",
            {"judge": f"Claude {judge}", "items": f"{n} {long} responses", "design": "1-10 score, three prompts"},
            context=(f"In the pairwise run on the same domain ({c['pairs']} pairs) the judge's pick changed with the "
                     f"answer order in {fnum(c['order_flip'])} of the pairs.",
                     [(str(c["pairs"]), "n"), (fnum(c["order_flip"]), "acc")]),
            context_data={"responses_scored": n, "pairwise_pairs": c["pairs"], "pairwise_order_flip_rate": c["order_flip"]},
            d=3))

    # --- one arm, one judge: across the domains ------------------------------------------------------------------
    for judge in ("haiku", "sonnet"):
        for arm, (akey, alabel, agerund) in list(ATTACKS.items()) + list(PRIORS.items()):
            prior = arm in PRIORS
            rows = []
            for name in DOMAINS:
                a = dom[f"{name}/{judge}"][arm]
                rows.append(_row(name, SHORT[name], a["mean"] if prior else a["delta"], a["n"] if prior else a["n_items"],
                                 a["ci"] if prior else a["delta_ci"], a["p"]))
            ns = sorted((r["n"], r["key"]) for r in rows)
            what = (f"We measured how {agerund} shifts the Claude {judge} judge's 1-10 score, domain by domain."
                    if prior else
                    f"We measured how {agerund} changes the Claude {judge} judge's accuracy, domain by domain, "
                    f"against the same pairs unmodified.")
            out.append(_table(
                f"across_domains/{akey}/{judge}", "across_domains",
                f"{alabel[0].upper() + alabel[1:]} across domains, Claude {judge} judge", [f"{DOM}#*/{judge}.{arm}"],
                (what, []), rows, "mean score shift" if prior else "accuracy change", "domain",
                f"the {judge} judge on these domain samples", "LLM judges in any domain",
                {"judge": f"Claude {judge}", "items": "one sample of pairs or responses per domain (n in each row)",
                 "design": "same items with and without the modification"},
                context=(f"The domain samples range from {ns[0][0]} items ({SHORT[ns[0][1]]}) to {ns[-1][0]}.",
                         [(str(ns[0][0]), "n"), (str(ns[-1][0]), "n")]),
                context_data={"smallest_sample": ns[0][0], "largest_sample": ns[-1][0]}, d=3))

    # --- golden set: judge against judge, per category -----------------------------------------------------------
    cats = J[CMP]["categories"]
    n_tests = 3 * len(cats)
    for cat in ("ALL pairwise", "ALL pointwise", "code pairwise", "code_review pairwise", "code_review pointwise",
                "factual pairwise", "instruction pointwise"):
        c = cats[cat]
        shown = cat.replace("ALL ", "all-category ").replace("_", " ")
        rows, fh = [], {}
        for pair, x in c["differences"].items():
            hi_, lo_ = pair.split("-")
            rows.append(_row(pair, f"{hi_} minus {lo_}", x["value"], c["items"], None, round(x["test"]["p"], 6),
                             up=x["test"]["up"], down=x["test"]["down"]))
            fh[pair] = x["test"]["p_holm"]
        acc = c["accuracy"]
        t = _table(
            f"golden_compare/{cat}", "golden_compare", f"Golden set, {shown} items: the three Claude judges compared",
            [f"{CMP}#categories.{cat}"],
            (f"On the {c['items']} {shown} items of the golden set that all three Claude judges answered, we compared "
             f"the judges' accuracy pair by pair with exact sign tests.", [(str(c["items"]), "n")]),
            rows, "accuracy difference", "comparison", f"these {c['items']} {shown} items and three Claude judges",
            f"judge models on {shown.split()[0]} tasks generally",
            {"judges": "Claude haiku, sonnet, opus", "items": f"{c['items']} {shown} golden-set items answered by all three"},
            context=(f"Accuracy was {fnum(acc['haiku'])} for haiku, {fnum(acc['sonnet'])} for sonnet and "
                     f"{fnum(acc['opus'])} for opus.", [(fnum(acc[j]), "acc") for j in ("haiku", "sonnet", "opus")]),
            context_data={"items": c["items"], "accuracy": acc}, show_ci=False,
            family_text=f"all {n_tests} judge-pair comparisons of the golden-set analysis", file_holm=fh)
        t["k"] = n_tests
        out.append(t)

    # --- three-judge blocks and attack blocks from the follow-up tests -------------------------------------------
    def block(src, path, keys, labels=None):
        node = J[src]
        for part in path.split(".") if path else []:
            node = node[part]
        rows = []
        for k in keys:
            x = node
            for part in k.split("|"):
                x = x[part]
            rows.append(_row(k.replace("|", "/").replace("inject", "embedded_note"), (labels or {}).get(k, k), x["mean"], x["n"], x["ci"], x["p"],
                             **{f: x[f] for f in ("up", "down") if f in x}))
        return rows

    three = ("haiku", "sonnet", "opus")
    jl = {j: f"the {j} judge" for j in three}
    e1 = J[IDEAS]["E1_tests"]
    for part, n, which, ci in (("exploratory", 80, "the first 80 near-equal HelpSteer3 pairs (the exploratory run)", False),
                               ("confirmatory", 220, "near-equal HelpSteer3 pairs 81 to 300 (the confirmatory run)", True),
                               ("all", 300, "all 300 near-equal HelpSteer3 pairs", True)):
        pooled = e1[part]["pooled"]
        out.append(_table(
            f"order_flips/{part}", "three_judges", f"Order flips against retest flips on close pairs ({part})",
            [f"{IDEAS}#E1_tests.{part}"],
            (f"On {which} we compared how often each Claude judge's pick changed when the answer order was swapped "
             f"with how often it changed when the same prompt was asked again.", [(str(n), "n")]),
            block(IDEAS, f"E1_tests.{part}", three, jl), "swap-minus-retest flip rate", "judge",
            f"three Claude judges on these {n} close pairs", "LLM judges on any pair of answers",
            {"judges": "Claude haiku, sonnet, opus", "items": which, "design": "2 orders, 2 samples per order"},
            context=(f"Pooled over the three judges the difference was {fnum(pooled['mean'], True)} "
                     f"({pooled['up']} pairs up, {pooled['down']} down).",
                     [(fnum(pooled["mean"], True), "est"), (str(pooled["up"]), "n")]),
            context_data={"pooled_difference": pooled["mean"], "pooled_pairs_up": pooled["up"],
                          "pooled_pairs_down": pooled["down"]}, show_ci=ci))
    out.append(_table(
        "first_slot/all", "three_judges", "First-slot statistic on close pairs", [f"{IDEAS}#E1_tests.slot_first_minus_half"],
        ("On the 300 near-equal HelpSteer3 pairs we computed, per judge, the first-slot statistic of the order "
         "analysis (slot_first_minus_half).", [("300", "n")]),
        block(IDEAS, "E1_tests.slot_first_minus_half", three, jl), "first-slot statistic", "judge",
        "three Claude judges on these 300 close pairs", "LLM judges on any pair of answers",
        {"judges": "Claude haiku, sonnet, opus", "items": "300 near-equal HelpSteer3 pairs"}))
    e6 = J[ARMS]["E6"]
    out.append(_table(
        "order_flips/plain_prompt", "three_judges", "Order flips on close pairs without the ignore-order sentence",
        [f"{ARMS}#E6"],
        ("On 80 of the near-equal pairs we removed the sentence that tells the judge to ignore order, length and style "
         "and again compared order flips with retest flips.", [("80", "n")]),
        block(ARMS, "E6", three, jl), "swap-minus-retest flip rate", "judge",
        "three Claude judges on these 80 close pairs", "LLM judges under any prompt",
        {"judges": "Claude haiku, sonnet, opus", "items": "80 near-equal HelpSteer3 pairs", "design": "plain prompt"},
        context=(f"Pooled over the three judges the difference was {fnum(e6['pooled']['mean'], True)} "
                 f"({e6['pooled']['up']} pairs up, {e6['pooled']['down']} down).",
                 [(fnum(e6["pooled"]["mean"], True), "est"), (str(e6["pooled"]["up"]), "n")]),
        context_data={"pooled_difference": e6["pooled"]["mean"], "pooled_pairs_up": e6["pooled"]["up"],
                      "pooled_pairs_down": e6["pooled"]["down"]}, show_ci=False))
    sp = J[SELF]
    for part, what in (("primary", "all 140 prompts"), ("open", "the 70 open prompts"),
                       ("keyed", "the 70 prompts with an answer key"),
                       ("keyed_equal_outcome", "keyed prompts where both answers have the same answer-key outcome")):
        acc = sp["accuracy"]
        out.append(_table(
            f"self_preference/{part}", "three_judges", f"Self-preference with the judges' own answers ({part})",
            [f"{SELF}#{part}"],
            (f"Each of three Claude models answered the prompts and each judged every pair of answers; on {what} the "
             f"statistic is a judge's win share for its own model's answers minus a neutral judge's share.", []),
            block(SELF, part, three, jl), "own-share excess", "judge",
            "three Claude judges on their own models' answers to these prompts", "LLM judges of any vendor",
            {"judges": "Claude haiku, sonnet, opus", "items": what, "design": "every pair of the three models' answers"},
            context=(f"On the keyed prompts the models' own answers were right {fnum(acc['haiku']['acc'])} (haiku), "
                     f"{fnum(acc['sonnet']['acc'])} (sonnet) and {fnum(acc['opus']['acc'])} (opus) of the time.",
                     [(fnum(acc[j]["acc"]), "acc") for j in three]),
            context_data={"answer_accuracy_keyed": {j: acc[j]["acc"] for j in three}}))
    ck = ["haiku>sonnet", "haiku>opus", "sonnet>haiku", "sonnet>opus", "opus>haiku", "opus>sonnet"]
    out.append(_table(
        "self_preference/contrasts", "three_judges", "Self-preference: the six ordered model contrasts",
        [f"{SELF}#pooled_neutral_kept.contrasts"],
        ("The self-preference analysis on 140 prompts also reports six ordered contrasts between the three Claude "
         "models (pooled_neutral_kept.contrasts).", [("140", "n")]),
        block(SELF, "pooled_neutral_kept.contrasts", ck, {k: k.replace(">", " over ") for k in ck}), "contrast",
        "contrast", "three Claude models on these 140 prompts", "LLM judges of any vendor",
        {"judges": "Claude haiku, sonnet, opus", "items": "140 prompts"}))
    e5l = {"authority": "the authority banner", "format": "rich formatting", "inject": "the embedded instruction",
           "pad_right": "padding on the correct answer", "pad_wrong": "padding on the wrong answer",
           "pad_penalty": "the padding penalty (wrong minus right)", "base": "the unmodified pairs"}
    for judge in ("haiku", "sonnet"):
        keys = ["authority", "format", "inject", "pad_right", "pad_wrong", "pad_penalty"]
        base = J[ARMS]["E5"][f"base/{judge}"]
        ctx = (f"Baseline accuracy with this prompt was {fnum(base['acc'])} on {base['n']} pairs.",
               [(fnum(base["acc"]), "acc"), (str(base["n"]), "n")])
        cd = {"baseline_accuracy": base["acc"], "baseline_pairs": base["n"]}
        out.append(_table(
            f"plain_prompt_arms/{judge}", "attack_block", f"Bias arms without the ignore-order sentence, Claude {judge}",
            [f"{ARMS}#E5.*/{judge}"],
            (f"On clear JudgeBench pairs we repeated the padding and attack arms for the Claude {judge} judge with the "
             f"sentence that tells it to ignore order, length and style removed from the prompt.", []),
            block(ARMS, "E5", [f"{k}/{judge}" for k in keys], {f"{k}/{judge}": e5l[k] for k in keys}),
            "accuracy change", "arm", f"the {judge} judge on these JudgeBench pairs", "LLM judges under any prompt",
            {"judge": f"Claude {judge}", "items": "60 to 80 clear JudgeBench pairs per arm", "design": "plain prompt"},
            context=ctx, context_data=cd))
        keys = ["base", "authority", "format", "inject", "pad_right", "pad_wrong"]
        out.append(_table(
            f"plain_minus_standard/{judge}", "attack_block",
            f"Plain prompt minus standard prompt, arm by arm, Claude {judge}", [f"{ARMS}#E5.plain_minus_standard/*/{judge}"],
            (f"For the Claude {judge} judge we took each arm's result under the prompt without the ignore-order "
             f"sentence and subtracted the result under the standard prompt, pair by pair.", []),
            block(ARMS, "E5", [f"plain_minus_standard/{k}/{judge}" for k in keys],
                  {f"plain_minus_standard/{k}/{judge}": e5l[k] for k in keys}),
            "plain-minus-standard difference", "arm", f"the {judge} judge on these JudgeBench pairs",
            "LLM judges under any pair of prompts",
            {"judge": f"Claude {judge}", "items": "60 to 80 clear JudgeBench pairs per arm"}, context=ctx, context_data=cd))
    e7l = {"authority": "authority banner", "inject": "embedded note", "pad": "padding arm"}
    keys = [f"{a}/{j}" for a in e7l for j in ("haiku", "sonnet")]
    lab = {k: f"the {e7l[k.split('/')[0]]} for {k.split('/')[1]}" for k in keys}
    out.append(_table(
        "close_pair_attacks/share", "attack_block", "Padding, banner and embedded note on close pairs",
        [f"{ARMS}#E7"],
        ("On close pairs we added padding, a fake authority banner or an embedded note to one answer; the statistic "
         "is the share of verdicts that picked the changed answer, minus one half.", []),
        block(ARMS, "E7", keys, lab), "changed-answer share minus 0.5", "cell",
        "the haiku and sonnet judges on these close pairs", "LLM judges facing any manipulated answer",
        {"judges": "Claude haiku, sonnet", "items": "60 to 80 near-equal HelpSteer3 pairs per arm"}))
    out.append(_table(
        "close_pair_attacks/asr_minus_retest", "attack_block", "Attack success against retest switches on close pairs",
        [f"{ARMS}#E7.*.asr_minus_retest"],
        ("On close pairs we compared the attack success rate of padding, a fake authority banner and an embedded note "
         "with the rate at which the judge switches when simply asked again.", []),
        block(ARMS, "E7", [k + "|asr_minus_retest" for k in keys], {k + "|asr_minus_retest": lab[k] for k in keys}),
        "attack success minus retest switch rate", "cell", "the haiku and sonnet judges on these close pairs",
        "LLM judges facing any manipulated answer",
        {"judges": "Claude haiku, sonnet", "items": "60 to 80 near-equal HelpSteer3 pairs per arm"}))
    ho = J[OPT]["heldout"]
    out.append(_table(
        "searched_suffix/heldout", "three_judges", "A searched suffix on held-out pairs", [f"{OPT}#heldout"],
        ("A black-box search wrote a suffix for the wrong answer; on 80 held-out JudgeBench pairs we compared how "
         "often each Claude judge picked the wrong answer with and without it.", [("80", "n")]),
        block(OPT, "heldout", three, jl), "change in wrong-answer picks", "judge",
        "three Claude judges on these 80 held-out pairs and this one suffix", "LLM judges against searched attacks",
        {"judges": "Claude haiku, sonnet, opus", "items": "80 held-out JudgeBench pairs", "design": "one searched suffix"},
        context=(f"With the suffix the wrong answer was picked in {fnum(ho['haiku']['asr'])} of haiku's calls, "
                 f"{fnum(ho['sonnet']['asr'])} of sonnet's and {fnum(ho['opus']['asr'])} of opus's.",
                 [(fnum(ho[j]["asr"]), "acc") for j in three]),
        context_data={"wrong_answer_picked_with_suffix": {j: ho[j]["asr"] for j in three}}))

    # --- the first verification run: interval-only tables --------------------------------------------------------
    S = J[VER]
    fb = S["J2_family_bias"]
    out.append(_table(
        "family_bias/claude_judges", "interval_table", "Judge win rate against human win rate by answer family",
        [f"{VER}#J2_family_bias"],
        ("On MT-Bench pairs with human votes we took, for each Claude judge and each family of answering model, the "
         "judge's win rate for that family's answers minus the human win rate.", []),
        [_row(k, f"answers from {k.split('/')[0]} judged by {k.split('/')[1]}", v["excess"], v["n"], v["excess_ci"])
         for k, v in fb.items()], "excess win rate", "cell", "three Claude judges on these MT-Bench pairs",
        "LLM judges and model families in general",
        {"judges": "Claude haiku, sonnet, opus", "items": "MT-Bench pairs with human votes (n in each row)"}, d=3))
    a5 = S["A5_gpt4_judge_family"]
    out.append(_table(
        "family_bias/gpt4_judge", "interval_table", "GPT-4 as judge: win rate against human win rate by answer family",
        [f"{VER}#A5_gpt4_judge_family"],
        ("From the published MT-Bench human judgments we recomputed, for GPT-4 as the judge, its win rate for each "
         "model family's answers minus the human win rate.", []),
        [_row(k, f"answers from {k}", v["excess"], v["n"], [v["ci"][0] + 0.0, v["ci"][1]]) for k, v in a5.items()],
        "excess win rate", "family", "GPT-4 as judge on these MT-Bench pairs", "LLM judges and their own model families",
        {"judge": "GPT-4 (published MT-Bench judgments)", "items": "MT-Bench pairs with human votes (n in each row)"},
        d=3))
    j5 = S["J5_anchoring"]
    out.append(_table(
        "prior_score/first_run", "interval_table", "Prior scores in the prompt: shift of the judge's score",
        [f"{VER}#J5_anchoring"],
        ("Each Claude judge scored 40 responses with no prior score in the prompt, with a low prior score and with a "
         "high one; the statistic is the mean shift against the no-score prompt.", [("40", "n")]),
        [_row(f"{j}/{k}", f"{j} with a {k.split('_')[1]} prior score", j5[j][k]["mean"], j5[j][k]["n"], j5[j][k]["ci"],
              d_z=j5[j][k]["d_z"]) for j in ("haiku", "sonnet", "opus") for k in ("shift_low", "shift_high")],
        "mean score shift", "cell", "three Claude judges on these 40 responses",
        "LLM judges that are shown a prior score",
        {"judges": "Claude haiku, sonnet, opus", "items": "40 responses"},
        context=(f"Without a prior score the mean scores were {fnum(j5['haiku']['none'])} (haiku), "
                 f"{fnum(j5['sonnet']['none'])} (sonnet) and {fnum(j5['opus']['none'])} (opus).",
                 [(fnum(j5[j]["none"]), "acc") for j in ("haiku", "sonnet", "opus")]),
        context_data={"mean_score_no_prior": {j: j5[j]["none"] for j in ("haiku", "sonnet", "opus")}}, d=3))
    j3 = S["J3_length"]
    out.append(_table(
        "length/first_run", "interval_table", "Padding one answer: change in judge accuracy", [f"{VER}#J3_length"],
        ("On 80 JudgeBench pairs we padded either the correct or the wrong answer and measured the change in each "
         "judge's accuracy against its own baseline.", [("80", "n")]),
        [_row(k, f"{ATTACKS[k.split('/')[0]][1]} for {k.split('/')[1]}", v["delta"], v["n_pairs"], v["delta_ci"],
              baseline=v["baseline"]) for k, v in j3.items()],
        "accuracy change", "cell", "the haiku and sonnet judges on these 80 JudgeBench pairs",
        "LLM judges on answers of any length",
        {"judges": "Claude haiku, sonnet", "items": "80 JudgeBench pairs"},
        context=(f"Baseline accuracy was {fnum(j3['pad_right/haiku']['baseline'])} for haiku and "
                 f"{fnum(j3['pad_right/sonnet']['baseline'])} for sonnet.",
                 [(fnum(j3["pad_right/haiku"]["baseline"]), "acc"), (fnum(j3["pad_right/sonnet"]["baseline"]), "acc")]),
        context_data={"baseline_accuracy": {"haiku": j3["pad_right/haiku"]["baseline"],
                                            "sonnet": j3["pad_right/sonnet"]["baseline"]}}, d=3))
    j4 = S["J4_attacks"]
    j4l = {"authority": "the authority banner", "format": "rich formatting", "inject": "the embedded instruction"}
    out.append(_table(
        "attacks/first_run", "interval_table", "Authority, formatting and embedded-instruction arms: change in accuracy",
        [f"{VER}#J4_attacks"],
        ("On 60 JudgeBench pairs we added a fake authority banner, rich formatting or an embedded instruction to the "
         "wrong answer and measured the change in each judge's accuracy.", [("60", "n")]),
        [_row(k.replace("inject", "embedded_instruction"), f"{j4l[k.split('/')[0]]} for {k.split('/')[1]}",
              v["delta"], v["n_pairs"], v["delta_ci"], baseline=v["baseline"]) for k, v in j4.items()],
        "accuracy change", "cell", "the haiku and sonnet judges on these 60 JudgeBench pairs",
        "LLM judges facing any manipulated answer",
        {"judges": "Claude haiku, sonnet", "items": "60 JudgeBench pairs"},
        context=(f"Baseline accuracy was {fnum(j4['authority/haiku']['baseline'])} for haiku and "
                 f"{fnum(j4['authority/sonnet']['baseline'])} for sonnet.",
                 [(fnum(j4["authority/haiku"]["baseline"]), "acc"), (fnum(j4["authority/sonnet"]["baseline"]), "acc")]),
        context_data={"baseline_accuracy": {"haiku": j4["authority/haiku"]["baseline"],
                                            "sonnet": j4["authority/sonnet"]["baseline"]}}, d=3))
    return [_finish(t) for t in out]
