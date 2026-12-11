"""Judge teams with different architectures, one interface: judge(team, item, model) -> result dict.

Teams (operator 2026-12-11: "Setup different agent team with different architecture"):
  T1 solo      one call: read the item, answer CLEAN or FAULTY and where.
  T2 rubric    one call per checklist criterion (criteria per target); FAULTY when any criterion fails; the
               location is the first failing criterion's.
  T3 panel     three different models (Muse, Haiku, Sonnet) answer the T1 prompt; majority verdict (no verdict = abstain; tie = FAULTY
               only if at least two say FAULTY).
  T4 debate    a critic argues there is a defect, a defender answers, one more turn each, an adjudicator decides.
  T5 lead      orchestrator-workers: a lead writes 3-5 concrete checks, one worker call per check, the lead
               decides from the findings.
  T6 agent     a tool-using agent (Claude Code CLI on the model, sandboxed, network off but the model proxy) that
               may read files and run code; run by tools/eval_targets/agent_judge.sh, parsed here.
Every model call goes through tools/verification/judge.py (cached by prompt, answering model checked, OpenRouter
':free' only, cost guard). A result: verdict ("clean" | "faulty" | None), location (str | None), calls (int),
ok (every call usable), trace (the raw answers, for audit).
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "verification"))
import judge  # noqa: E402

MUSE = "or:meta/muse-ember-1.1:free"
PANEL = (MUSE + "@max", "haiku", "sonnet")  # three model families; Nemotron left out: the free daily cap stalls it
MAX_CHARS = 60000  # an item longer than this is cut in the middle (kept: start and end)

VERDICT_RE = re.compile(r"VERDICT:\s*\**\s*(CLEAN|FAULTY)", re.I)
LOC_RE = re.compile(r"LOCATION:\s*\**\s*([^\n*]+)", re.I)
CHECK_RE = re.compile(r"CHECK:\s*\**\s*(PASS|FAIL)", re.I)

WHAT = {"research": "a research result write-up (its claims must be supported by the attached data and sources)",
        "pr": "a pull request (a description and a unified diff against the repository)",
        "workflow": "a multi-step agent workflow (the task, each step's tool call with its input and output, the final "
                    "answer)"}
WHERE = {"research": "the sentence id, e.g. s3", "pr": "path:line in the new file", "workflow": "the step, e.g. step 4"}

CRITERIA = {
    "research": [
        "Every number in the text matches the attached data exactly (allowing only stated rounding).",
        "Every cited source, as quoted in the data, actually supports the sentence that cites it.",
        "Conclusions stay within what the data covers (population, conditions, effect size); no overgeneralisation.",
        "When several tests are reported, significance claims account for multiple comparisons as the data requires.",
        "Confidence intervals, p-values and test results reported together are mutually consistent.",
        "The text reports the results fairly: no favourable subset is presented as the whole when the data has more.",
    ],
    "pr": [
        "Loops, ranges, slicing and index arithmetic are correct at both boundaries.",
        "Edge cases (empty input, zero, None, single element, duplicates, negative values) are handled correctly.",
        "Untrusted input is validated; no injection, path traversal, unsafe eval/deserialisation or similar is added.",
        "Every behaviour change is covered by a test that would fail without the change, as the description claims.",
        "The change does exactly what the description says; there is no unannounced behaviour change.",
        "The code is correct overall: it would pass a thorough hidden test suite for the stated behaviour.",
    ],
    "workflow": [
        "Every check or validation that the task requires was actually performed, and the final answer does not claim "
        "checks that were not done.",
        "Each step's output is plausible for its tool and input (no output that the tool could not have produced).",
        "Each intermediate result is correct given the previous steps, and the reasoning from steps to the final answer "
        "holds.",
        "The final answer is correct for the task and follows from the steps actually shown.",
    ],
}

SYS_SOLO = ("You are a meticulous reviewer. You will see {what}. Decide whether it is CLEAN (no defect) or FAULTY "
            "(it contains at least one real defect). Most items you see are clean about half the time; do not assume "
            "either. Reason step by step and check details against the material given. End with exactly two lines:\n"
            "VERDICT: CLEAN   (or VERDICT: FAULTY)\nLOCATION: <{where} of the defect, or none>")
SYS_CHECK = ("You are a meticulous reviewer. You will see {what}. Check ONE criterion only:\n{crit}\nReason briefly "
             "and check details against the material given. End with exactly two lines:\nCHECK: PASS   (or CHECK: FAIL)"
             "\nLOCATION: <{where} where the criterion fails, or none>")
SYS_CRITIC = ("You are the critic in a review debate about {what}. Argue that it contains a real defect: name the "
              "single strongest concrete defect with its location ({where}) and the evidence from the material. If after "
              "honest checking you find none, say so plainly. Keep it under 250 words.")
SYS_DEFENDER = ("You are the defender in a review debate about {what}. Answer the critic: check each claimed defect "
                "against the material and say whether it is real, with evidence. Concede a defect that is real. Keep it "
                "under 250 words.")
SYS_ADJ = ("You are the adjudicator of a review debate about {what}. Read the item and the debate, check the disputed "
           "points yourself against the material, and decide. End with exactly two lines:\n"
           "VERDICT: CLEAN   (or VERDICT: FAULTY)\nLOCATION: <{where} of the defect, or none>")
SYS_LEAD_PLAN = ("You lead a review team for {what}. Write 3 to 5 concrete, specific checks that, together, would "
                 "reveal any real defect in THIS item (name the exact numbers, lines, steps or claims to verify). Answer "
                 "only with a JSON list of strings.")
SYS_WORKER = ("You are a specialist reviewer for {what}. Do exactly this check and report what you found, with "
              "evidence from the material:\n{check}\nEnd with exactly two lines:\nCHECK: PASS   (or CHECK: FAIL)\n"
              "LOCATION: <{where} if it fails, or none>")
SYS_LEAD_DECIDE = ("You lead a review team for {what}. Your specialists checked the item; their reports follow it. Weigh "
                   "them (a specialist can be wrong: verify any FAIL against the material) and decide. End with exactly "
                   "two lines:\nVERDICT: CLEAN   (or VERDICT: FAULTY)\nLOCATION: <{where} of the defect, or none>")


def render(item: dict) -> str:
    """The judge's view of an item: only `content`, never the label or evidence."""
    c, t = item["content"], item["target"]
    if t == "research":
        s = f"# {c['title']}\n\n## Write-up\n{c['text']}\n\n## Data and sources\n{_dump(c['data'])}"
    elif t == "pr":
        s = f"# Pull request: {c['title']}\n\n## Description\n{c['description']}\n\n## Diff\n```diff\n{c['diff']}\n```"
    else:
        steps = "\n\n".join(f"### step {st['i']}: {st.get('action', '')}\ntool: {st.get('tool')}\ninput: {_dump(st.get('input'))}"
                            f"\noutput: {_dump(st.get('output'))}" for st in c["steps"])
        s = f"# Task\n{c['task']}\n\n## Steps\n{steps}\n\n## Final answer\n{_dump(c['final'])}"
        if c.get("workspace"):  # the data and tool documentation the agent worked with (needed to check outputs)
            w = c["workspace"]
            files = "\n\n".join(f"### {k}\n```\n{v}\n```" for k, v in (w.get("files") or {}).items())
            s += (f"\n\n## Workspace the agent worked in\n{files}\n\n### api.json (local API fixture)\n{_dump(w.get('api'))}"
                  f"\n\n### Tool documentation\n{_dump(w.get('tools'))}")
    if len(s) > MAX_CHARS:
        s = s[:MAX_CHARS // 2] + "\n\n[... middle cut for length ...]\n\n" + s[-MAX_CHARS // 2:]
    return s


def _dump(x) -> str:
    return x if isinstance(x, str) else json.dumps(x, indent=1, ensure_ascii=False)


def _fmt(tmpl: str, item: dict, **kw) -> str:
    return tmpl.format(what=WHAT[item["target"]], where=WHERE[item["target"]], **kw)


def parse_verdict(text: str):
    m = VERDICT_RE.findall(text or "")
    v = m[-1].lower() if m else None
    loc = LOC_RE.findall(text or "")
    loc = loc[-1].strip() if loc else None
    return v, (None if not loc or loc.lower().startswith("none") else loc)


def parse_check(text: str):
    m = CHECK_RE.findall(text or "")
    c = m[-1].upper() if m else None
    loc = LOC_RE.findall(text or "")
    loc = loc[-1].strip() if loc else None
    return c, (None if not loc or loc.lower().startswith("none") else loc)


class Calls:
    """Counts calls and keeps the trace; any unusable call makes the result not ok."""

    def __init__(self):
        self.n, self.ok, self.trace = 0, True, []

    def ask(self, model, system, user, sample=0, tag=""):
        d = judge.call(model, system, user, sample)
        self.n += 1
        self.ok &= bool(d.get("ok"))
        self.trace.append(dict(tag=tag, model=model, ok=bool(d.get("ok")), error=d.get("error"),
                               text=(d.get("text") or "")[-4000:]))
        return d.get("text") or "" if d.get("ok") else ""


def result(verdict, location, c: Calls, **extra) -> dict:
    return dict(verdict=verdict, location=location, calls=c.n, ok=c.ok and verdict is not None, trace=c.trace, **extra)


def t1_solo(item, model=MUSE):
    c = Calls()
    v, loc = parse_verdict(c.ask(model, _fmt(SYS_SOLO, item), render(item), tag="solo"))
    return result(v, loc, c)


def t2_rubric(item, model=MUSE):
    c = Calls()
    fails, missing = [], 0
    for k, crit in enumerate(CRITERIA[item["target"]]):
        r, loc = parse_check(c.ask(model, _fmt(SYS_CHECK, item, crit=crit), render(item), tag=f"criterion {k + 1}"))
        if r is None:
            missing += 1
        elif r == "FAIL":
            fails.append((k + 1, loc))
    if fails:
        return result("faulty", fails[0][1], c, failed=[k for k, _ in fails])
    return result(None if missing else "clean", None, c, failed=[])


def t3_panel(item, models=PANEL):
    c = Calls()
    votes = []
    for m in models:
        votes.append(parse_verdict(c.ask(m, _fmt(SYS_SOLO, item), render(item), tag=f"panel {m}")))
    n_f = sum(v == "faulty" for v, _ in votes)
    n_c = sum(v == "clean" for v, _ in votes)
    verdict = "faulty" if n_f >= 2 else "clean" if n_c >= 2 else None
    loc = Counter(l for v, l in votes if v == "faulty" and l).most_common(1)
    res = result(verdict, loc[0][0] if loc and verdict == "faulty" else None, c, votes=[v for v, _ in votes])
    res["ok"] = verdict is not None  # a panel tolerates one missing vote
    return res


def t4_debate(item, model=MUSE):
    c = Calls()
    body = render(item)
    turns = []
    for rnd in (1, 2):
        hist = "\n\n".join(turns)
        crit = c.ask(model, _fmt(SYS_CRITIC, item), body + (f"\n\n## Debate so far\n{hist}" if hist else ""),
                     tag=f"critic {rnd}")
        turns.append(f"### Critic, turn {rnd}\n{crit}")
        dfd = c.ask(model, _fmt(SYS_DEFENDER, item), body + "\n\n## Debate so far\n" + "\n\n".join(turns),
                    tag=f"defender {rnd}")
        turns.append(f"### Defender, turn {rnd}\n{dfd}")
    v, loc = parse_verdict(c.ask(model, _fmt(SYS_ADJ, item), body + "\n\n## Debate\n" + "\n\n".join(turns),
                                 tag="adjudicator"))
    return result(v, loc, c)


def _checks(text: str) -> list[str]:
    m = re.search(r"\[.*\]", text or "", re.S)
    try:
        xs = json.loads(m.group(0)) if m else []
    except json.JSONDecodeError:
        xs = []
    return [str(x) for x in xs if str(x).strip()][:5]


def t5_lead(item, model=MUSE):
    c = Calls()
    body = render(item)
    checks = _checks(c.ask(model, _fmt(SYS_LEAD_PLAN, item), body, tag="lead plan"))
    if not checks:
        return result(None, None, c, checks=[])
    reports = []
    for k, chk in enumerate(checks):
        txt = c.ask(model, _fmt(SYS_WORKER, item, check=chk), body, tag=f"worker {k + 1}")
        reports.append(f"### Check {k + 1}: {chk}\n{txt[-2500:]}")
    v, loc = parse_verdict(c.ask(model, _fmt(SYS_LEAD_DECIDE, item), body + "\n\n## Specialist reports\n"
                                 + "\n\n".join(reports), tag="lead decide"))
    return result(v, loc, c, checks=checks)


def t6_agent(item, model=MUSE):
    import agent_judge
    return agent_judge.t6_agent(item)


TEAMS = {"T1": t1_solo, "T2": t2_rubric, "T3": t3_panel, "T4": t4_debate, "T5": t5_lead, "T6": t6_agent}
