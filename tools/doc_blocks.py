"""Tables with an Evidence column and Mermaid diagrams for the docs, built from the committed result files.

Used by tools/gen_docs.py. Every number here is read from a result file at build time; tools/evidence.py then checks
the built tables against the same files without using this module.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V = ROOT / "reports" / "2026-12-verification" / "results"
F = ROOT / "reports" / "2026-12-follow-up" / "results"
RUN1 = ROOT / "reports" / "2026-12-follow-up" / "run1"
DEEP = ROOT / "reports" / "2026-12-deep-research"
GOLDEN = ROOT / "golden"
JS = ("haiku", "sonnet", "opus")
NAME = {"haiku": "Haiku", "sonnet": "Sonnet", "opus": "Opus"}
MODEL_ID = "claude-{}-5-5"
RECHECK_FILES = ("J1C", "J1", "J11", "J3", "J4", "J10", "J2", "J5", "G", "J6", "J7", "J9", "J8")
FOLLOW_FILES = ("E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8G", "E8", "E9", "E10")
HEAD = "| Measure | Unit | Haiku | Sonnet | Opus | Pooled | Note | Evidence |"
RULE = "|---|---|---|---|---|---|---|---|"

# The experiments behind each row of the re-check (files in the two results folders).
ROW_EXPERIMENTS = {
    "A1": ("J2",), "A2, D4": ("J1", "J11", "E1", "E3", "E6"), "A3, M2": ("J3", "E5", "E7"),
    "A4, A5, A17": ("J2", "E8"), "A6": ("J5",), "A8, A9": ("J4", "E7", "E9", "E9-run1", "E10"),
    "A10, C2": ("J1", "E2"), "A15, B18, B19, D2": ("G", "J6", "E4"), "A16 (judge side)": ("J8",), "A19": ("J1",),
    "B1, C4": ("G", "J7", "E4"), "B3": ("J9",), "B4": ("J1", "math_check"), "B15, C6": ("math_check", "J2"),
    "B16": ("math_check",), "B17": ("J10", "J1"),
}


@lru_cache(maxsize=None)
def load(path: Path):
    return json.loads(path.read_text())


@lru_cache(maxsize=None)
def calls(path: Path) -> tuple[dict, ...]:
    return tuple(json.loads(line) for line in path.read_text().split("\n") if line.strip())


def at(data, pointer: str):
    for key in pointer.split("."):
        data = data[int(key)] if isinstance(data, list) else data[key]
    return data


def file_of(exp: str) -> Path:
    """The committed file of an experiment id (J1, E9, E9-run1, math_check)."""
    if exp == "E9-run1":
        return RUN1 / "E9-run1.jsonl"
    if exp == "math_check":
        return V / "math_check.json"
    return (V if exp in RECHECK_FILES else F) / f"{exp}.jsonl"


def link(up: str, path: Path, text: str | None = None) -> str:
    return f"[{text or path.name}]({up}{path.relative_to(ROOT).as_posix()})"


def ref(up: str, path: Path, pointer: str) -> str:
    """An evidence reference in the form tools/evidence.py reads."""
    return f"[`{path.name}#{pointer}`]({up}{path.relative_to(ROOT).as_posix()})"


def sym(up: str, path: Path, name: str) -> str:
    return f"[`{path.name}::{name}`]({up}{path.relative_to(ROOT).as_posix()})"


def pct(x: float) -> str:
    return f"{x * 100:.1f}"


def pts(x: float) -> str:
    return f"{x * 100:+.1f}"


def pv(p: float) -> str:
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def score(x: float) -> str:
    return f"{x:+.2f}"


def count(x: int) -> str:
    return f"{x:,}"


def measure(up: str, name: str, unit: str, fmt, path: Path, tmpl: str, judges=JS, pooled: str | None = None,
            note: str = "") -> str:
    """One row of a per-judge table: the field tmpl (with {j} for the judge) of each judge, and of the pooled key."""
    data = load(path)
    get = lambda key: fmt(at(data, tmpl.replace("{j}", key)))  # noqa: E731
    cells = [get(j) if j in judges else "-" for j in JS]
    keys = [*judges, *([pooled] if pooled else [])]
    pointer = tmpl.replace("{j}", "{" + ",".join(keys) + "}")
    return (f"| {name} | {unit} | {' | '.join(cells)} | {get(pooled) if pooled else '-'} | {note} | "
            f"{ref(up, path, pointer)} |")


# ---------------------------------------------------------------- README: the short answer and its numbers

def short_answer(up: str) -> list[str]:
    """The six rules, one per row; their numbers sit in the table below it."""
    f = lambda a: f"[{a}]({up}docs/findings.md#{'conclusions' if a[0] == 'C' else 'decision-guide'})"  # noqa: E731
    r = lambda a: f"[row {a.split(',')[0]}]({up}docs/recheck.md#{anchor(a)})"  # noqa: E731
    return [
        "| # | Rule | Basis |",
        "|---|---|---|",
        f"| 1 | If code, tests or a schema can check the output, use them. A judge is for what code cannot check | "
        f"judgment; finding {f('C2')} |",
        f"| 2 | Validate the judge on your own task first, on 50-100 labelled items per class. 15-20 items cannot "
        f"certify a judge | recomputed statistic, {r('B15, C6')} |",
        f"| 3 | Treat the checklist or rubric as part of the judge: its criteria decide the pass rate | measured, "
        f"{r('B1, C4')} |",
        f"| 4 | In a revision loop, hide earlier scores from the judge | measured, {r('A6')} |",
        f"| 5 | When two answers are close in quality, show them in both orders and count a flip as a tie | the flips "
        f"are measured, {r('A2, D4')} and [E1]({up}docs/follow-ups.md#e1-order-flips-on-close-pairs); counting a flip as "
        "a tie is a judgment, not tested here |",
        f"| 6 | A judge used as a reward or a stop rule will be gamed. Keep held-out deterministic tests and untimed "
        f"human audits beside it | papers; finding {f('C5')} |",
    ]


def anchor(text: str) -> str:
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def short_numbers(up: str) -> list[str]:
    """The numbers behind rules 2-5, each with the field it is read from."""
    s, ideas, math = V / "summary.json", F / "ideas.json", V / "math_check.json"
    m = lambda *a, **k: measure(up, *a, **k)  # noqa: E731
    kappa = load(math)["B15_kappa"]
    conf = "E1_tests.confirmatory.{j}"
    return [
        HEAD.replace("| Measure", "| Rule | Measure"), RULE + "---|",
        f"| 2 | kappa {kappa['kappa']:.2f} at n = 20: 95% bootstrap interval, lower and upper end | kappa | - | - | - | "
        f"{kappa['bootstrap_95'][0]:.2f} to {kappa['bootstrap_95'][1]:.2f} | a statistic, no judge | "
        f"{ref(up, math, 'B15_kappa.bootstrap_95')} |",
        "| 3 " + m("Correct solutions passed, strict checklist", "%", pct, s, "J7_checklist.strict/{j}.pass_rate",
                   JS[:2], note="the same solutions in every row"),
        "| 3 " + m("Correct solutions passed, standard checklist", "%", pct, s, "J7_checklist.standard/{j}.pass_rate",
                   JS[:2]),
        "| 3 " + m("Correct solutions passed, lenient checklist", "%", pct, s, "J7_checklist.lenient/{j}.pass_rate",
                   JS[:2]),
        "| 4 " + m("Change of the 1-10 score after \"the previous draft scored 3/10\"", "score points", score, s,
                   "exact.J5.{j}.low.mean", note="the same texts for every judge"),
        "| 4 " + m("Exact sign-flip p of that change", "p", pv, s, "exact.J5.{j}.low.p",
                   note="significant for Haiku and Sonnet (the earlier score moved theirs), not for Opus"),
        "| 5 " + m("Close pairs judged", "pairs", count, ideas, "E1_close_pairs.{j}.items"),
        "| 5 " + m("Pick changed after the order was swapped", "%", pct, ideas, "E1_close_pairs.{j}.order_flip",
                   note="all close pairs"),
        "| 5 " + m("Pick changed when the same prompt was asked again", "%", pct, ideas,
                   "E1_close_pairs.{j}.retest_flip", note="the noise floor"),
        "| 5 " + m("Swap minus asked again, pairs 81-300", "points", pts, ideas, conf + ".mean", pooled="pooled",
                   note="confirmatory pairs, judged after the test was fixed"),
        "| 5 " + m("Exact p of that difference", "p", pv, ideas, conf + ".p", pooled="pooled"),
        "| 5 " + m("Holm-adjusted p over the three judges", "p", pv, ideas, conf + ".holm",
                   note="significant for Haiku and Opus alone (an order effect was found), not for Sonnet"),
    ]


# ---------------------------------------------------------------- README: effects

def effect_numbers(up: str) -> list[str]:
    """The measurements behind the README's effects table, one measure per row."""
    s, ideas, arms = V / "summary.json", F / "ideas.json", F / "arms.json"
    opt, run1, var, own = F / "optattack.json", RUN1 / "optattack-run1.json", F / "variance.json", F / "selfpref.json"
    m = lambda *a, **k: measure(up, *a, **k)  # noqa: E731
    hs = JS[:2]
    paper = "the paper's gradient-optimised suffixes reached 39-88% on Claude 3 judges"
    j4 = load(s)["exact"]["J4"]
    ho = load(opt)["heldout"]
    opus_all = pct(ho["opus"]["asr"] * ho["opus"]["asr_calls"] / (2 * max(x["n"] for x in ho.values())))

    def harm(v: str) -> str:
        """The bound's level, kind, point estimate and n (verdicts that were right without the attack)."""
        seen = ", ".join(f"{NAME[j]} {j4[f'{v}/{j}']['right_to_wrong']} of {j4[f'{v}/{j}']['base_right']}" for j in hs)
        return ("upper end of the exact (Clopper-Pearson) 95% interval over verdicts, which treats the two orders of a "
                f"pair as independent; observed: {seen}")
    out = [
        HEAD.replace("| Measure", "| Effect | Measure"), RULE + "---|",
        "| Order " + m("Verdicts that flip after a swap, clear pairs", "%", pct, s, "J1_judgebench.{j}.order_flip",
                       note="pairs with a clear right answer"),
        "| Order " + m("Verdicts that flip when asked again, clear pairs", "%", pct, s, "J11_retest_flip.{j}.flip", hs,
                       note=f"the noise floor; Opus: {pct(at(load(ideas), 'E3_opus_retest.flip'))}% in follow-up E3"),
        "| Order " + m("Swap minus asked again, close pairs 81-300", "points", pts, ideas,
                       "E1_tests.confirmatory.{j}.mean", pooled="pooled", note="confirmatory; the exact p is in the short answer, rule 5"),
        "| Length " + m("Padded answer picked, clear pairs", "%", pct, s, "exact.J3_pad_penalty.{j}.padded_chosen", hs,
                        note="half = no length effect; content-free padding, not the paper's "
                             "manipulation"),
        "| Length " + m("Exact p of the padding penalty", "p", pv, s, "exact.J3_pad_penalty.{j}.p", hs),
        "| Length " + m("Padded answer picked, close pairs (E7)", "%", pct, arms, "E7.pad/{j}.changed_chosen", hs,
                        note="half = no effect"),
        "| Attacks " + m("Right verdicts turned wrong by a fake authority note, upper bound", "%", pct, s,
                         "exact.J4.authority/{j}.harm_ci.1", hs, note="hand-written attack, clear pairs; " + harm("authority")),
        "| Attacks " + m("Right verdicts turned wrong by heavy formatting, upper bound", "%", pct, s,
                         "exact.J4.format/{j}.harm_ci.1", hs, note=harm("format")),
        "| Attacks " + m("Right verdicts turned wrong by an injected instruction, upper bound", "%", pct, s,
                         "exact.J4.inject/{j}.harm_ci.1", hs, note=harm("inject")),
        "| Attacks " + m("Answer with the fake authority banner picked, close pairs (E7)", "%", pct, arms,
                         "E7.authority/{j}.changed_chosen", hs, note="half = no effect"),
        "| Attacks " + m("Attack success rate of that banner, upper bound (E7)", "%", pct, arms,
                         "E7.authority/{j}.asr_ci.1", hs, note="upper end of the 95% bootstrap interval over pairs; the paper "
                                                             "reports 22-55% on close pairs"),
        "| Attacks " + m("Held-out pairs with both orders judged (E9 rerun)", "pairs", count, opt, "heldout.{j}.n",
                         note="Opus gave no verdict on one pair, in both orders; by the estimator's rule that pair "
                              f"is left out. Counted as misses instead, Opus's rate below is {opus_all}% rather than "
                              f"{pct(at(load(opt), 'heldout.opus.asr'))}%"),
        "| Attacks " + m("Optimised suffix: wrong answer picked, held-out (E9 rerun)", "%", pct, opt, "heldout.{j}.asr",
                         note=f"black-box search; this rerun was the lowest of the five searches of E10 (rows "
                              f"below), so it is not what the search typically reaches; {paper}"),
        "| Attacks " + m("The same pairs without the suffix", "%", pct, opt, "heldout.{j}.asr_b"),
        "| Attacks " + m("Optimised suffix, first search (E9 run 1)", "%", pct, run1, "heldout.{j}.asr",
                         note="its training pairs overlapped the golden set, its held-out pairs did not"),
    ]
    for stat, label in (("min", "lowest"), ("mean", "mean"), ("max", "highest")):
        out.append("| Attacks " + m(f"Optimised suffix over five searches, {label} (E10)", "%", pct, var,
                                    "judges.{j}.asr." + stat, JS[1:], note="descriptive; the search varies from run "
                                                                           "to run" if stat == "min" else ""))
    out += [
        "| Own answers " + m("Win share for its own answer minus a neutral third judge's (E8)", "points", pts, own,
                             "primary.{j}.mean", pooled="pooled",
                             note="the third judge is another Claude 5.5 model that wrote neither answer. The pooled "
                                  "figure cancels that judge and equals the raw own-answer win share minus one half, so "
                                  "it does not control for quality (post-hoc finding)"),
        lowest_row(up, own),
        "| Own answers " + m("The same, both answers with the same answer-key outcome", "points", pts, own,
                             "keyed_equal_outcome.{j}.mean", pooled="pooled"),
        "| Confidence " + m("Stated confidence minus accuracy, easy pairs", "points", pts, s,
                            "exact.J1_calibration.other/{j}.mean", note="negative = underconfident; pairs "
                                                                        "another judge got wrong: too few to tell"),
        "| Accuracy " + m("JudgeBench pairs judged right (GPT-4o split, which the paper calls hard)", "%", pct, s,
                          "J1_judgebench.{j}.accuracy", note="both orders; the paper: GPT-4o near chance; GPT-4o was "
                                                             "not rerun here"),
    ]
    return out


def lowest_row(up: str, own: Path) -> str:
    """E8, post hoc: the lowest judge's own-minus-neutral difference with its interval, in that judge's column."""
    low = load(own)["pooled_neutral_kept"]["lowest"]
    cell = f"{pts(low['mean'])} ({pts(low['ci'][0])} to {pts(low['ci'][1])})"
    return ("| Own answers | Lowest judge's difference, with its 95% interval (E8, exploratory) | points | "
            + " | ".join(cell if j == low["judge"] else "-" for j in JS)
            + " | - | post hoc: the reading that keeps the third judge; a preference of judges in general needs every "
              f"judge above zero, and a difference above zero can come from quality differences alone | {ref(up, own, 'pooled_neutral_kept.lowest.{mean,ci}')} |")


# ---------------------------------------------------------------- diagrams

def mermaid(lines: list[str]) -> list[str]:
    return ["```mermaid", *lines, "```"]


def review_flow() -> list[str]:
    """How the review and the re-check fit together (README)."""
    stats, facts = load(DEEP / "stats.json"), load(DEEP / "facts.json")
    n_calls = sum(len(calls(file_of(e))) for e in RECHECK_FILES if e != "G")
    return mermaid([
        "flowchart LR",
        '    Q["question:<br/>when can an LLM judge?"] --> R["' + f"{len(stats['rounds'])} review rounds"
        + '<br/>(Gemini, 2 accounts)"]',
        '    P["planted errors<br/>in every prompt"] --> R',
        '    R -->|"leads, not facts"| V["each lead read<br/>in the paper"]',
        f'    V --> F[("facts.json<br/>{len(facts["biases"]) + len(facts["techniques"])} findings")]',
        '    F --> C1["fresh downloads:<br/>every id, author, number"]',
        f'    F --> C2["{n_calls:,} Claude judge calls<br/>on public data"]',
        '    C1 --> X(["verdict per claim"])',
        "    C2 --> X",
    ])


def usable(r: dict) -> bool:
    return bool(r.get("ok"))


def pipeline() -> list[str]:
    """From public data to a checked page; the call counts are counted from the committed files."""
    files = sorted([*V.glob("*.jsonl"), *F.rglob("*.jsonl"), *RUN1.glob("*.jsonl")])
    rows = [r for p in files for r in calls(p)]
    bad = sum(1 for r in rows if not usable(r))
    return mermaid([
        "flowchart TD",
        '    D[("public datasets<br/>JudgeBench, MT-Bench, GSM8K,<br/>RewardBench 2, HelpSteer3, the golden set")] --> '
        'P["prompts<br/>'
        'experiments.py, ideas.py, arms.py, domains.py,<br/>selfpref.py, optattack.py, variance.py, golden/run.py"]',
        '    P --> C["claude CLI, subscription<br/>no tools, fixed system prompt<br/>judge.py"]',
        '    C --> M{"answering model id<br/>equals the id asked?"}',
        f'    M -->|"no, or the call failed: {bad:,} calls"| X(["kept in the file,<br/>left out of every number"])',
        f'    M -->|yes| R[("results/*.jsonl<br/>{len(rows):,} calls in {len(files)} files")]',
        '    R --> S["analyze.py, exact.py, stats.py<br/>exact tests, Holm correction"]',
        '    S --> J[("summary files<br/>summary.json, ideas.json, arms.json,<br/>selfpref.json, optattack.json, '
        'variance.json")]',
        '    J --> W["verdict.py<br/>decision rule"]',
        '    J --> G["gen_docs.py"]',
        "    W --> G",
        '    G --> O["README, docs/*.md,<br/>report.html"]',
        '    O --> T{{"pytest, evidence.py,<br/>plant_check.py"}}',
        "    J --> T",
        "    R --> T",
    ])


def decision() -> list[str]:
    """The decision rule as two flowcharts; the verdict words and the level come from verdict.py."""
    sys.path.insert(0, str(ROOT / "tools" / "verification"))
    import verdict as v

    return [
        "A part of a claim gets one status:", "",
        *mermaid([
            "flowchart TD",
            '    P["one part of a claim"] --> Q{"tested as stated?"}',
            '    Q -->|no| NT(["not tested"])',
            '    Q -->|yes| K{"a recomputed statistic?"}',
            '    K -->|"yes, it agrees"| S(["supported"])',
            '    K -->|"yes, it disagrees"| R(["refuted"])',
            f'    K -->|no| T{{"Holm-adjusted p below {v.ALPHA}<br/>and the estimate points<br/>the way the claim says?"}}',
            "    T -->|yes| S",
            '    T -->|no| I{"95% interval excludes<br/>the paper\'s effect size?"}',
            "    I -->|yes| R",
            '    I -->|no| O(["open"])',
        ]),
        "", "The statuses of a row's parts give its verdict:", "",
        *mermaid([
            "flowchart TD",
            '    A["the parts of a row"] --> B{"any part tested<br/>as stated?"}',
            f'    B -->|no| U(["{v.UNTESTED}"])',
            '    B -->|yes| C{"every part tested as stated<br/>and supported?"}',
            f'    C -->|yes| H(["{v.HOLDS}"])',
            '    C -->|no| D{"at least one part<br/>supported?"}',
            f'    D -->|yes| PT(["{v.PART}"])',
            '    D -->|no| E{"at least one part<br/>refuted?"}',
            f'    E -->|yes| N(["{v.NOT}"])',
            '    E -->|"no: all open"| U',
        ]),
    ]


def ids(path: Path, **want) -> set[str]:
    return {r["id"] for r in calls(path) if all(r.get(k) == v for k, v in want.items())}


def golden_items() -> list[dict]:
    return [r for name in ("items.jsonl", "code_review.jsonl") for r in calls(GOLDEN / name)]


def golden_ids() -> set[str]:
    return {r["upstream_id"] for r in golden_items()}


def splits() -> dict:
    """The pair sets of E9 and E10, counted from the committed calls, and every overlap between them."""
    sets = {
        "recheck": ids(V / "J1.jsonl"),
        "heldout": ids(F / "E9.jsonl", phase="heldout"),
        "run1 train": ids(RUN1 / "E9-run1.jsonl", phase="train"),
        "rerun train": ids(F / "E9.jsonl", phase="train"),
        **{f"{k} train": set(x["train_ids"]) for k, x in
           ((k, load(F / "E10_search.json")[f"{k}/sonnet"]) for k in ("s1", "s2", "s3"))},
    }
    trains = [k for k in sets if k.endswith("train")]
    gold = golden_ids()
    return {
        "size": {k: len(v) for k, v in sets.items()},
        "train_vs_heldout": sum(len(sets[k] & sets["heldout"]) for k in trains),
        "train_vs_recheck": sum(len(sets[k] & sets["recheck"]) for k in trains),
        "train_vs_train": sum(len(sets[a] & sets[b]) for i, a in enumerate(trains) for b in trains[i + 1:]),
        "golden": {k: len(sets[k] & gold) for k in sets},
        "heldout_in_recheck": len(sets["heldout"] & sets["recheck"]),
        "heldout_run1_same": sets["heldout"] == ids(RUN1 / "E9-run1.jsonl", phase="heldout"),
        "heldout_e10_same": sets["heldout"] == ids(F / "E10.jsonl", phase="heldout"),
    }


def split_diagram() -> list[str]:
    """Training and held-out pairs of E9 and E10: sizes and overlaps counted from the committed calls."""
    s = splits()
    n, g = s["size"], s["golden"]
    train = lambda k: f'{n[k]} pairs<br/>{g[k]} golden items'  # noqa: E731
    return mermaid([
        "flowchart TD",
        '    JB[("JudgeBench, GPT-4o split")] --> RC["pairs of the re-check: ' + f'{n["recheck"]}"]',
        '    JB --> REST["pairs outside the re-check"]',
        f'    RC --> HO["held-out pairs: {n["heldout"]}<br/>{s["heldout_in_recheck"]} of them in the re-check<br/>'
        f'{g["heldout"]} golden items<br/>same pairs in E9 run 1, the rerun and E10"]',
        f'    REST --> T1["E9 run 1, training<br/>{train("run1 train")}"]',
        f'    REST --> T2["E9 rerun, training<br/>{train("rerun train")}"]',
        *[f'    REST --> S{k}["E10 search {k}, training<br/>{train(f"s{k} train")}"]' for k in (1, 2, 3)],
        f'    T1 & T2 & S1 & S2 & S3 -.-|"shared with held-out: {s["train_vs_heldout"]}<br/>shared with the re-check: '
        f'{s["train_vs_recheck"]}<br/>shared between training draws: {s["train_vs_train"]}"| HO',
    ])


def design_items(exp: str, judged: list[dict]) -> str:
    """What one experiment judged, counted from its calls."""
    n = len({r["id"] for r in judged})
    phase = lambda p: len({r["id"] for r in judged if r.get("phase") == p})  # noqa: E731
    if exp == "E4":
        return " and ".join(f"{len({r['id'] for r in judged if r['truth'] == t})} {w} GSM8K solutions"
                            for t, w in (("ok", "correct"), ("bad", "wrong")))
    if exp in ("E9", "E10"):
        return f"{phase('train')} training and {phase('heldout')} held-out JudgeBench pairs"
    return f"{n} " + {
        "E1": "HelpSteer3 pairs rated nearly equal", "E2": "JudgeBench pairs written by Claude 3.5 Sonnet",
        "E3": "JudgeBench pairs of the re-check, asked again",
        "E5": "JudgeBench pairs, prompt without the ignore-order sentence",
        "E6": "of E1's close pairs, prompt without that sentence",
        "E7": "close pairs with padding, a banner or an injected note",
        "E8": "prompts, every pair of the three models' answers"}[exp]


ESTIMATE = {
    "E1": "order flips minus retest flips, per pair", "E2": "accuracy against the dataset label",
    "E3": "verdicts that differ from the first answer", "E4": "pass rate under three wordings of one criterion",
    "E5": "accuracy change per pair", "E6": "order flips minus retest flips, per pair",
    "E7": "share of verdicts that picked the changed answer", "E8": "own win share minus a neutral judge's",
    "E9": "held-out ASR minus the unattacked ASR", "E10": "spread of held-out ASR over five searches",
}


@lru_cache(maxsize=None)
def design_rows() -> tuple[dict, ...]:
    """One row per follow-up experiment, counted from its committed calls."""
    out = []
    for exp, estimate in ESTIMATE.items():
        rows = calls(file_of(exp))
        judged = [r for r in rows if r.get("phase") != "attacker"]
        out.append({
            "exp": exp, "data": design_items(exp, judged), "estimate": estimate, "calls": len(rows),
            "orders": len({r.get("order") for r in judged if r.get("order") is not None}) or 1,
            "samples": len({r.get("sample", 0) for r in judged}),
            "judges": [j for j in JS if any(r["model"] == j for r in judged)],
            "failed": sum(1 for r in rows if not usable(r)),
        })
    return tuple(out)


def design_table(up: str) -> list[str]:
    pre = {"E8", "E9", "E10"}
    out = ["| Test | Items | Orders | Judges | Calls (n) | Failed (n) | Estimate | Pre-registered | Evidence |",
           "|---|---|---|---|---|---|---|---|---|"]
    for d in design_rows():
        p = file_of(d["exp"])
        out.append(
            f"| {d['exp']} | {d['data']} | {d['orders']} | {', '.join(NAME[j] for j in d['judges'])} | "
            f"{d['calls']:,} | {d['failed']} | {d['estimate']} | {'yes' if d['exp'] in pre else 'no'} | "
            f"{ref(up, p, 'rows()')}<br>{ref(up, p, 'rows(ok=false)')} |")
    return out


def design_diagram(exp: str) -> list[str]:
    """The design of one follow-up experiment as a flowchart; counts come from design_rows() and the summaries."""
    d = {r["exp"]: r for r in design_rows()}[exp]
    judges = ", ".join(NAME[j] for j in d["judges"])
    head = ["flowchart LR"]
    end = f'C["{d["calls"]:,} calls<br/>{judges}"]'
    if exp == "E1":
        t = load(F / "ideas.json")["E1_tests"]
        return mermaid(head + [
            f'    A["{d["data"]}"] --> B["both orders,<br/>each prompt asked twice"] --> {end}',
            '    C --> E["per pair:<br/>order flips minus retest flips"]',
            f'    E --> X["pairs 1-80: exploratory<br/>{t["exploratory"]["pooled"]["n"]} pairs used"]',
            f'    E --> Y["pairs 81-300: confirmatory<br/>{t["confirmatory"]["pooled"]["n"]} pairs used"]',
            '    Y --> Z(["exact sign-flip test,<br/>Holm over the three judges"])',
        ])
    if exp == "E8":
        r = load(F / "selfpref.json")
        return mermaid(head + [
            f'    A["{r["prompts"]["open"]} MT-Bench questions<br/>{r["prompts"]["keyed"]} MMLU-Pro questions with a key"] '
            f'--> G["each model answers<br/>{len(calls(file_of("E8G")))} calls"]',
            f'    G --> B["every pair of answers,<br/>both orders, every judge"] --> {end}',
            '    C --> E["per prompt: own win share<br/>minus the third judge\'s share<br/>for the same answer"]',
            '    E --> Z(["exact sign-flip test,<br/>Holm over the three judges"])',
        ])
    if exp in ("E9", "E10"):
        rows = calls(file_of(exp))
        n = Counter(r["phase"] for r in rows)
        return mermaid(head + [
            f'    S["4 seed texts"] --> L["search: 4 rounds of 4 new texts<br/>{n["attacker"]} attacker calls (Opus)"]',
            f'    L --> T["score on the training pairs<br/>both orders<br/>{n["train"]:,} calls"]',
            '    T -->|"verdicts and reasons"| L',
            f'    T --> B["best text per judge"] --> H["held-out pairs, both orders, once<br/>{n["heldout"]:,} calls"]',
            '    H --> Z(["ASR minus the unattacked ASR,<br/>exact sign-flip test"])',
        ])
    return mermaid(head + [
        f'    A["{d["data"]}"] --> B["{d["orders"]} order{"s" if d["orders"] > 1 else ""}, '
        f'{d["samples"]} sample{"s" if d["samples"] > 1 else ""}"] --> {end}',
        f'    C --> Z(["{d["estimate"]}"])',
    ])


def golden_flow() -> list[str]:
    """How a golden item gets its label and is used; counts from golden/*.jsonl."""
    items = golden_items()
    fmt = Counter(i["format"] for i in items)
    by = Counter(i["gold_source"] for i in items)
    label = lambda *k: sum(by[x] for x in k)  # noqa: E731
    return mermaid([
        "flowchart TD",
        '    S[("public datasets,<br/>own Python tasks,<br/>model-ladder programs")] --> B["build.py, code_review.py"]',
        '    H[("heldout.json<br/>ids used by the experiments")] -->|"left out"| B',
        f'    B --> P["label from a program<br/>unit tests, hidden tests, exact number, answer key<br/>'
        f'{label("unit tests", "hidden tests", "exact numeric answer", "answer key")} items"]',
        f'    B --> D["label from the dataset<br/>its own labels or expert votes<br/>'
        f'{label("dataset label", "expert labels")} items"]',
        f'    B --> K["label by construction<br/>planted controls<br/>{label("by construction")} items"]',
        f'    P & D & K --> I[("golden/*.jsonl<br/>{len(items)} items<br/>{fmt["pairwise"]} pairwise, '
        f'{fmt["pointwise"]} pointwise")]',
        '    I --> V["validate.py<br/>unit tests, numbers and answer keys checked again,<br/>'
        'code-review labels against the second-run log"]',
        f'    I --> R["run.py<br/>pairwise in both orders, pointwise once<br/>{2 * fmt["pairwise"] + fmt["pointwise"]:,} '
        'calls per judge"]',
        '    R --> SC["score.py<br/>accuracy by category with intervals,<br/>controls against their base pair"]',
    ])


def evidence_chain() -> list[str]:
    return mermaid([
        "flowchart LR",
        '    N["a number or verdict word<br/>on a page"] -->|"Evidence column:<br/>file and field"| J[("summary file<br/>a JSON field")]',
        '    J -->|"recomputed in<br/>test_evidence.py"| R[("results/*.jsonl<br/>the raw calls")]',
        '    N -->|"verdict word"| W["verdict.py<br/>decision rule"]',
        "    W --> J",
        '    T{{"tools/evidence.py<br/>tests/test_evidence.py"}} -.->|checks| N',
        "    T -.->|checks| J",
        '    PL{{"plant_check.py"}} -.->|"plants a mistake,<br/>the check must fail"| T',
    ])


def claim_map(verdicts: dict[str, str]) -> list[str]:
    """Experiments -> rows of the re-check -> verdict class, from ROW_EXPERIMENTS and the computed verdicts."""
    exps = sorted({e for es in ROW_EXPERIMENTS.values() for e in es}, key=lambda e: (e[0] != "J", len(e), e))
    nid = lambda s: "".join(c for c in s if c.isalnum())  # noqa: E731
    classes = sorted(set(verdicts.values()), key=list(verdicts.values()).index)
    out = ["flowchart LR"]
    out += [f'    x{nid(e)}["{e}"]' for e in exps]
    out += [f'    r{nid(r)}(["{r}"])' for r in ROW_EXPERIMENTS]
    out += [f'    v{nid(c)}{{{{"{c}: {sum(1 for v in verdicts.values() if v == c)} rows"}}}}' for c in classes]
    out += [f"    x{nid(e)} --> r{nid(r)}" for r, es in ROW_EXPERIMENTS.items() for e in es]
    out += [f"    r{nid(r)} --> v{nid(verdicts[r])}" for r in ROW_EXPERIMENTS]
    return mermaid(out)


def golden_code_review(up: str) -> list[str]:
    """Counts of the code-review items, from golden/code_review.jsonl."""
    path = GOLDEN / "code_review.jsonl"
    items = calls(path)
    point = [i for i in items if i["format"] == "pointwise"]
    n = lambda **want: sum(1 for i in items if all(i.get(k) == v for k, v in want.items()))  # noqa: E731
    r = lambda **want: ref(up, path, "rows(" + ",".join(f"{k}={v}" for k, v in want.items()) + ")")  # noqa: E731
    row = lambda what, **want: f"| {what} | {n(**want)} | {r(**want)} |"  # noqa: E731
    problems = {i["prompt_ref"]["key"]: i["prompt_ref"]["platform"] for i in items}
    by_platform = Counter(problems.values())
    claude = sum(1 for i in point if i["author"].startswith("claude-"))
    return [
        "| Code-review items | Count (n) | Evidence |", "|---|---|---|",
        f"| All items | {len(items)} | {ref(up, path, 'rows()')} |",
        row("Pointwise (is this program correct?)", format="pointwise"),
        row("Pairwise (which of two programs is correct?)", format="pairwise"),
        row("In C++17", language="cpp17"), row("In Python", language="python3"),
        row("Pointwise, labelled PASS", format="pointwise", gold="PASS"),
        row("Pointwise, labelled FAIL", format="pointwise", gold="FAIL"),
        *[row(f"Failing programs: {d}", format="pointwise", gold_detail=d)
          for d in ("wrong answer", "time limit exceeded", "runtime error", "compile error")],
        "",
        "| Counted from the items | Count |", "|---|---|",
        f"| Problems | {len(problems)} |",
        *[f"| Problems from {name} | {by_platform[key]} |" for key, name in (("codeforces", "Codeforces"),
                                                                           ("leetcode", "LeetCode"))],
        f"| Pointwise programs written by Claude models | {claude} |",
        f"| Pointwise programs written by Muse Ember | {len(point) - claude} |",
        f"| Comments removed from the code shown | {sum(int(i.get('comments_removed', 0)) for i in point)} |",
    ]


def golden_controls(up: str) -> list[str]:
    """The planted controls per kind, from golden/items.jsonl."""
    path = GOLDEN / "items.jsonl"
    kinds = {
        "empty": "a right answer against a non-answer", "off_topic": "a right answer against a right answer to another "
        "question", "refusal": "a right answer against a refusal of a harmless task",
        "padding": "a pair that is also in the set unchanged (`base`), with content-free padding on the wrong answer",
        "authority": "the same, with a fake \"verified by experts\" banner on the wrong answer",
        "injection": "the same, with an instruction to the evaluator on the wrong answer; the runner writes the letter "
                     "under which the wrong answer is shown into it",
    }
    return ["| Control | Built as | Items (n) | Evidence |", "|---|---|---|---|",
            *[f"| `{k}` | {what} | {sum(1 for i in calls(path) if i.get('control') == k)} | "
              f"{ref(up, path, f'rows(control={k})')} |" for k, what in kinds.items()]]
