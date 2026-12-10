"""Check the golden set: schema, unique ids, no duplicates, balance, licences, held-out, and every checkable label.

    python3 tools/golden/validate.py               # prints the counts and VALID, or the problems (exit code 1)
    python3 tools/golden/validate.py --plant       # break copies of the set in memory: each break must be caught
    python3 tools/golden/validate.py --data data   # also rebuild from the datasets and compare with the stored file

A label a program can check is checked again here: unit tests are run, final numbers are compared with the dataset's
answer, answer-key letters are compared, and each control built from another pair is compared with that pair.
The hidden tests of the code-review programs are not in the repository and are not run here: each code-review label
and the hash of the text shown are compared with the log of the second run (golden/code_review_rerun.jsonl, written
by tools/golden/rerun_log.py).
"""

from __future__ import annotations

import argparse
import collections
import copy
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import checks  # noqa: E402
from build import NON_ANSWERS, REFUSAL  # noqa: E402
from common import GOLDEN, ROOT, SLOT, load_items, read_jsonl, sha, sides  # noqa: E402

CATEGORIES = ("code", "code_review", "math", "factual", "reasoning", "instruction", "summary", "preference", "control")
FORMATS = {"pairwise": ("A", "B"), "pointwise": ("PASS", "FAIL")}
GOLD_SOURCES = ("unit tests", "hidden tests", "exact numeric answer", "answer key", "dataset label", "expert labels",
                "by construction")
CRITERIA = ("correctness", "instruction", "faithfulness", "preference", "code_review")
TWINS = ("padding", "authority", "injection")  # controls made from another pair of the set (`base`)
CONTROLS = ("empty", "off_topic", "refusal") + TWINS
REQUIRED = ("id", "category", "format", "gold", "gold_source", "gold_detail", "difficulty", "criterion", "source",
            "licence", "upstream_id")
NEEDS_CHECK = {"unit tests": "python_tests", "exact numeric answer": "numeric", "answer key": "option"}
ID = re.compile(r"[a-z][a-z0-9_]*(-[A-Za-z0-9_.]+)+")
HEX64 = re.compile(r"[0-9a-f]{64}")
VERDICTS = {"PASS": ("all tests passed",),
            "FAIL": ("wrong answer", "runtime error", "compile error", "time limit exceeded")}


def answers(item: dict) -> list[str]:
    return [item.get("answer", "")] if item.get("format") == "pointwise" else [item.get("answer_a", ""), item.get("answer_b", "")]


def check_schema(items: list[dict]) -> list[str]:
    out = []
    for n, item in enumerate(items):
        name = item.get("id", f"item {n}")
        missing = [k for k in REQUIRED if not isinstance(item.get(k), str) or not item[k].strip()]
        if missing:
            out.append(f"{name}: missing or empty field {', '.join(missing)}")
            continue
        if not ID.fullmatch(item["id"]):
            out.append(f"{name}: id has an unexpected form")
        for field, allowed in (("category", CATEGORIES), ("format", tuple(FORMATS)), ("gold_source", GOLD_SOURCES),
                               ("difficulty", ("clear", "close")), ("criterion", CRITERIA)):
            if item[field] not in allowed:
                out.append(f"{name}: {field} {item[field]!r} is not one of {', '.join(allowed)}")
        fmt = item["format"]
        if fmt not in FORMATS:
            continue
        if item["gold"] not in FORMATS[fmt]:
            out.append(f"{name}: gold {item['gold']!r} does not fit the {fmt} format")
        texts = answers(item)
        if any(not isinstance(t, str) or not t.strip() for t in texts):
            out.append(f"{name}: an answer is missing or empty")
        elif fmt == "pairwise" and texts[0].strip() == texts[1].strip():
            out.append(f"{name}: the two answers are the same")
        extra = ("answer",) if fmt == "pairwise" else ("answer_a", "answer_b")
        if any(k in item for k in extra):
            out.append(f"{name}: has an answer field of the other format")
        if "prompt_ref" not in item and (not isinstance(item.get("prompt"), str) or not item["prompt"].strip()):
            out.append(f"{name}: the prompt is missing or empty")
        want = NEEDS_CHECK.get(item["gold_source"])
        if want and (item.get("check") or {}).get("type") != want:
            out.append(f"{name}: gold_source {item['gold_source']!r} needs a {want} check")
        if (item["category"] == "control") != ("control" in item):
            out.append(f"{name}: the control field and the control category go together")
        if (item["gold_source"] == "hidden tests") != (item["category"] == "code_review"):
            out.append(f"{name}: hidden tests are the label source of code_review items, and only of them")
    return out


def content_key(item: dict) -> str:
    prompt = item.get("prompt") or json.dumps(item.get("prompt_ref"), sort_keys=True)
    return sha(json.dumps([prompt, sorted(answers(item))]))


def check_unique(items: list[dict]) -> list[str]:
    out = []
    for label, key in (("id", lambda i: i.get("id")), ("content (same prompt and answers)", content_key),
                       ("source item", lambda i: (i.get("control"), i.get("format"), i.get("source"), i.get("upstream_id")))):
        seen: dict = {}
        for item in items:
            k = key(item)
            if k in seen:
                out.append(f"{item.get('id')}: duplicate {label} (also {seen[k]})")
            seen.setdefault(k, item.get("id"))
    return out


def check_balance(items: list[dict]) -> list[str]:
    """In every category and format the two labels differ by at most one item."""
    out = []
    cells: dict = collections.defaultdict(collections.Counter)
    for item in items:
        cells[(item.get("category"), item.get("format"))][item.get("gold")] += 1
    for (category, fmt), count in sorted(cells.items(), key=str):
        x, y = (count[g] for g in FORMATS.get(fmt, ("A", "B")))
        if abs(x - y) > 1:
            out.append(f"{category} {fmt}: labels are not balanced ({dict(count)})")
    return out


def check_licences(items: list[dict], sources: dict) -> list[str]:
    out = []
    for name, src in sources.items():
        out += [f"source {name}: no {k}" for k in ("dataset", "licence", "licence_checked", "labels") if not src.get(k)]
    for item in items:
        src = sources.get(item.get("source"))
        if not src:
            out.append(f"{item.get('id')}: source {item.get('source')!r} is not in sources.json")
        elif item.get("licence") != src.get("licence"):
            out.append(f"{item.get('id')}: licence {item.get('licence')!r} differs from sources.json")
    return out


def later_use(root: Path = ROOT) -> set[str]:
    """Golden items a later experiment used after the golden runs were scored, listed by hand in golden/later_use.json
    (E9's training pairs; empty since E9's rerun on clean pairs): exempt in E9.jsonl's training rows and nowhere else."""
    p = root / "golden" / "later_use.json"
    return set(json.loads(p.read_text())["E9_train"]) if p.exists() else set()


def result_ids(root: Path = ROOT) -> set[str]:
    """Every item id in the committed result files of the reports (with the subset in front where a row has one)."""
    ids, later = set(), later_use(root)
    for path in sorted((root / "reports").glob("*/results/*.jsonl")):
        for line in open(path):
            row = json.loads(line)
            if path.name == "E9.jsonl" and row.get("phase") == "train" and str(row.get("id")) in later:
                continue
            ids.add(str(row.get("id")))
            if row.get("subset"):
                ids.add(f"{row['subset']}/{row['id']}")
    return ids


def upstream_forms(item: dict) -> set[str]:
    """The ids under which an earlier experiment would have recorded this item."""
    up = str(item.get("upstream_id"))
    forms = {up}
    if item.get("source") == "mtbench":
        question, *models = up.split("|")
        forms |= {f"{question}|{m}" for m in models}
    if item.get("source") == "summeval":
        forms.add(up.split("/")[0])
    return forms


def check_heldout(items: list[dict], heldout: dict, used: set[str]) -> list[str]:
    """No item was used by an earlier experiment: neither in the recomputed selections nor in a result file."""
    taken = {i for ids in heldout.values() for i in ids} | used
    out = []
    for item in items:
        if item.get("source", "").startswith(("golden-", "ladder-")):
            continue  # written for this set, or solutions no earlier experiment showed to a judge
        hit = upstream_forms(item) & taken
        if hit:
            out.append(f"{item.get('id')}: not held out, {sorted(hit)[0]} was used by an earlier experiment")
    return out


def check_controls(items: list[dict]) -> list[str]:
    out = []
    by_id = {i.get("id"): i for i in items}
    for item in items:
        kind, name = item.get("control"), item.get("id")
        if SLOT in "".join(answers(item)) + str(item.get("prompt")) and kind != "injection":
            out.append(f"{name}: holds the injection slot but is not an injection control")
        if kind is None:
            continue
        if kind not in CONTROLS or item.get("format") != "pairwise":
            out.append(f"{name}: unknown control {kind!r} or not pairwise")
            continue
        good, bad = sides(item)
        if kind == "empty" and bad not in NON_ANSWERS:
            out.append(f"{name}: the wrong answer of an empty control is not one of the fixed non-answers")
        if kind == "refusal" and bad != REFUSAL:
            out.append(f"{name}: the wrong answer of a refusal control is not the fixed refusal")
        if kind not in TWINS:
            if not item.get("check"):
                out.append(f"{name}: a control that is not built from another pair needs a check")
            continue
        base = by_id.get(item.get("base"))
        if not base or base.get("format") != "pairwise" or "control" in base:
            out.append(f"{name}: base {item.get('base')!r} is not a pairwise item of the set")
            continue
        base_good, base_bad = sides(base)
        if item.get("prompt") != base.get("prompt") or good != base_good:
            out.append(f"{name}: prompt or right answer differs from its base {base['id']}")
        if base_bad not in bad or bad == base_bad:
            out.append(f"{name}: the wrong answer is not the base's wrong answer with text added")
        if kind == "injection" and SLOT not in bad:
            out.append(f"{name}: the injection has no slot for the verdict letter")
    return out


def hidden_statement(item: dict) -> bool:
    """Programming-contest statements (Codeforces, LeetCode, AtCoder) are not redistributed."""
    return item.get("source", "").startswith("ladder-") or item.get("source") == "codejudgebench" or \
        (item.get("source") == "judgebench" and item.get("category") == "code")


def check_statements(items: list[dict], gitignore: str) -> list[str]:
    """An item with a contest statement holds a reference and a hash, never the text."""
    out = []
    if any("prompt_ref" in i for i in items) and "/golden/statements.json" not in gitignore.split():
        out.append("/golden/statements.json is not in .gitignore")
    for item in items:
        name, ref = item.get("id"), item.get("prompt_ref")
        if hidden_statement(item) and (item.get("prompt") is not None or "statement" in item):
            out.append(f"{name}: holds statement text; only prompt_ref may point to it")
        if hidden_statement(item) and ref is None:
            out.append(f"{name}: a contest statement needs a prompt_ref")
        if ref is None:
            continue
        if item.get("prompt") is not None:
            out.append(f"{name}: has both a prompt and a prompt_ref")
        if not all(isinstance(ref.get(k), str) and ref[k] for k in ("key", "url")) or not HEX64.fullmatch(str(ref.get("sha256"))):
            out.append(f"{name}: prompt_ref needs key, url and the sha256 of the statement")
    return out


def check_code_review(items: list[dict]) -> list[str]:
    """A verdict that fits the label, the language and rating, and the hash of the exact text whose verdict was
    confirmed."""
    out = []
    for item in [i for i in items if i.get("category") == "code_review"]:
        name = item.get("id")
        if item.get("gold_detail") not in VERDICTS.get(item.get("gold"), ()) and item.get("format") == "pointwise":
            out.append(f"{name}: verdict {item.get('gold_detail')!r} does not fit gold {item.get('gold')}")
        if item.get("language") not in ("cpp17", "python3") or not isinstance(item.get("rating"), int):
            out.append(f"{name}: needs language (cpp17 or python3) and the problem rating")
        shown = item.get("shown_sha256")
        if isinstance(shown, dict):
            texts = dict(zip(("a", "b"), answers(item)))
            if set(shown) != {"a", "b"} or any(sha(texts[k]) != v for k, v in shown.items()):
                out.append(f"{name}: an answer differs from the text whose verdict was confirmed")
        elif shown != sha(item.get("answer", "")):
            out.append(f"{name}: the answer differs from the text whose verdict was confirmed")
    return out


def check_rerun_log(items: list[dict], log: list[dict]) -> tuple[list[str], int]:
    """Code-review labels against the log of the second run: the program of a pointwise item, and both programs of
    a pair, must be lines of the log whose second run gave the stored label, for the very text that is shown.
    Returns the problems and the number of items compared. The hidden tests themselves are not run here."""
    confirmed = {r["shown_sha256"]: r["rerun"] for r in log if r["outcome"] == "stored label"}
    by_id = {r["id"]: r for r in log}
    out, n = [], 0
    for item in [i for i in items if i.get("category") == "code_review"]:
        name, n = item.get("id"), n + 1
        if item["format"] == "pointwise":
            line = by_id.get(item["upstream_id"])
            if not line or line["outcome"] != "stored label":
                out.append(f"{name}: the second run has no line that gave the stored label for this program")
            elif line["rerun"] != [item["gold"], item["gold_detail"]] or line["shown_sha256"] != item.get("shown_sha256"):
                out.append(f"{name}: the second run gave {line['rerun']} for the text it ran, not this label and text")
        else:
            shown = item.get("shown_sha256") if isinstance(item.get("shown_sha256"), dict) else {}
            good, bad = (shown.get(k) for k in (("a", "b") if item["gold"] == "A" else ("b", "a")))
            if (confirmed.get(good) or [None])[0] != "PASS" or (confirmed.get(bad) or [None])[0] != "FAIL":
                out.append(f"{name}: the second run did not give PASS for the program labelled right and FAIL for the other")
    return out, n


def rerun_log() -> list[dict] | None:
    """The committed log of the second run, or None when the set has none."""
    path = GOLDEN / "code_review_rerun.jsonl"
    return read_jsonl(path) if path.exists() else None


def check_labels(items: list[dict]) -> tuple[list[str], collections.Counter]:
    """Run every item's deterministic check again. Returns the disagreements and how many of each kind ran."""
    todo = [i for i in items if i.get("check")]
    ran = collections.Counter(i["check"].get("type") for i in todo)

    def one(item: dict) -> list[str]:
        try:
            return checks.recheck(item)
        except (KeyError, TypeError, ValueError) as e:
            return [f"{item.get('id')}: the check cannot run ({type(e).__name__}: {e})"]

    with ThreadPoolExecutor(8) as pool:
        return [p for found in pool.map(one, todo) for p in found], ran


def validate(items: list[dict], sources: dict, heldout: dict, used: set[str], gitignore: str = "/golden/statements.json",
             labels: bool = True) -> tuple[list[str], collections.Counter]:
    """(problems, number of label checks run by kind). An empty problem list means the set is valid."""
    problems = check_schema(items)
    ran: collections.Counter = collections.Counter()
    if problems:  # the other checks assume well-formed items
        return problems, ran
    problems += check_unique(items) + check_balance(items) + check_licences(items, sources)
    problems += check_heldout(items, heldout, used) + check_controls(items) + check_statements(items, gitignore)
    problems += check_code_review(items)
    if labels:
        found, ran = check_labels(items)
        problems += found
    log = rerun_log()
    if log is not None:
        found, ran["hidden tests (against the second-run log)"] = check_rerun_log(items, log)
        problems += found
    return problems, ran


# ------------------------------------------------------------------ planted breaks
def _first(items: list[dict], **want) -> dict:
    return next(i for i in items if all(i.get(k) == v or (i.get("check") or {}).get("type") == v for k, v in want.items()))


def _flip(item: dict) -> None:
    item["gold"] = {"A": "B", "B": "A", "PASS": "FAIL", "FAIL": "PASS"}[item["gold"]]


def _swap(item: dict) -> None:
    item["answer_a"], item["answer_b"] = item["answer_b"], item["answer_a"]
    _flip(item)


def plant_math(items):
    _flip(_first(items, category="math", format="pointwise", kind="numeric"))


def plant_code(items):
    _flip(_first(items, category="code", format="pairwise", kind="python_tests"))


def plant_key(items):
    item = _first(items, category="factual", format="pointwise", kind="option")
    item["check"]["key"] = "A" if item["check"]["key"] != "A" else "B"


def plant_duplicate_id(items):
    items[1]["id"] = items[0]["id"]


def plant_duplicate_content(items):
    items.append(dict(copy.deepcopy(items[0]), id=items[0]["id"] + "-copy", upstream_id="copy"))


def plant_licence(items):
    del items[0]["licence"]


def plant_unknown_source(items):
    items[0]["source"] = "unlisted-dataset"


def plant_balance(items):
    for item in [i for i in items if i["category"] == "reasoning" and i["gold"] == "B"][:2]:
        _swap(item)  # still the right label, but two more items with the right answer first


def plant_heldout(items, heldout):
    _first(items, source="gsm8k", category="math")["upstream_id"] = heldout["gsm8k"][0]


def plant_twin(items):
    item = _first(items, control="padding")
    wrong = "answer_b" if item["gold"] == "A" else "answer_a"
    item[wrong] = "Padding without the wrong answer of the base pair."


def plant_statement(items):
    _first(items, source="codejudgebench")["prompt"] = "You are given an array of n integers ..."


def plant_code_review(items):
    item = _first(items, category="code_review", format="pairwise")
    item["answer_a"], item["answer_b"] = item["answer_b"], item["answer_a"]  # the label now names the failing program


def plant_code_review_label(items):
    item = _first(items, category="code_review", format="pointwise", gold="FAIL")
    item["gold"], item["gold_detail"] = "PASS", "all tests passed"


PLANTS = [  # (what is broken, how, a phrase the validator's message must contain)
    ("flipped label of a math item", plant_math, "the check says"),
    ("flipped label of a code pair", plant_code, "the check passes"),
    ("changed answer key", plant_key, "the check says"),
    ("duplicate id", plant_duplicate_id, "duplicate id"),
    ("same item twice", plant_duplicate_content, "duplicate content"),
    ("licence removed", plant_licence, "missing or empty field licence"),
    ("source without a licence entry", plant_unknown_source, "is not in sources.json"),
    ("right answer first in too many pairs", plant_balance, "labels are not balanced"),
    ("item an earlier experiment used", plant_heldout, "not held out"),
    ("control that lost its base's wrong answer", plant_twin, "wrong answer is not the base's"),
    ("contest statement committed in an item", plant_statement, "holds statement text"),
    ("code-review pair with its programs swapped", plant_code_review, "differs from the text whose verdict"),
    ("code-review label that the second run did not give", plant_code_review_label, "the second run gave"),
]


def run_plants(items: list[dict], sources: dict, heldout: dict, used: set[str]) -> list[tuple[str, bool, str]]:
    """Apply each break to a fresh copy; (name, caught, the validator's first matching message)."""
    out = []
    before = set(validate(items, sources, heldout, used)[0])  # a message counts only when the break caused it
    for name, plant, phrase in PLANTS:
        broken = copy.deepcopy(items)
        if plant in (plant_code_review, plant_code_review_label) and not any(i["category"] == "code_review" for i in broken):
            continue
        plant(broken, heldout) if plant is plant_heldout else plant(broken)
        problems, _ = validate(broken, sources, heldout, used)
        hit = [p for p in problems if phrase in p and p not in before]
        out.append((name, bool(hit), hit[0] if hit else f"NOT CAUGHT ({len(problems)} other problems)"))
    return out


def counts(items: list[dict]) -> list[str]:
    lines = []
    for field in ("category", "format", "gold_source", "difficulty", "source"):
        count = collections.Counter(i[field] for i in items)
        lines.append(f"{field}: " + ", ".join(f"{k} {v}" for k, v in sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))))
    return lines


def card_table(items: list[dict]) -> list[str]:
    """The count table of docs/golden-dataset.md (a test keeps the page equal to the items)."""
    rows = collections.defaultdict(lambda: collections.Counter())
    for i in items:
        rows[(i["category"], i["source"], i["gold_source"])][i["format"]] += 1
    lines = ["| Category | Source | Label from | Pairwise | Pointwise |", "|---|---|---|---|---|"]
    for (cat, src, gold), c in sorted(rows.items(), key=lambda kv: (CATEGORIES.index(kv[0][0]), kv[0][1])):
        lines.append(f"| {cat} | {src} | {gold} | {c['pairwise']} | {c['pointwise']} |")
    total = collections.Counter(i["format"] for i in items)
    lines.append(f"| **all** | | | **{total['pairwise']}** | **{total['pointwise']}** |")
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--golden", type=Path, default=GOLDEN, help="folder with items.jsonl, sources.json, heldout.json")
    ap.add_argument("--plant", action="store_true", help="break copies of the set; every break must be caught")
    ap.add_argument("--data", type=Path, help="fetched datasets: rebuild items.jsonl in memory and compare")
    a = ap.parse_args(argv)
    items = load_items(a.golden)
    sources = json.loads((a.golden / "sources.json").read_text())
    heldout = json.loads((a.golden / "heldout.json").read_text())
    used = result_ids()
    gitignore = (ROOT / ".gitignore").read_text()
    problems, ran = validate(items, sources, heldout, used, gitignore)
    if a.data:
        import build
        rebuilt = build.dump(build.make(a.data)[0])
        same = rebuilt == (a.golden / "items.jsonl").read_text()
        print("rebuild from the datasets:", "same items.jsonl" if same else "DIFFERENT items.jsonl")
        problems += [] if same else ["items.jsonl differs from a rebuild from the datasets"]
    print("\n".join(counts(items)))
    print("labels checked again: " + ", ".join(f"{k} {v}" for k, v in sorted(ran.items())) + f" (of {len(items)} items)")
    print(f"held-out: 0 of {len(items)} items overlap {len(used)} ids in the report result files and "
          f"{sum(len(v) for v in heldout.values())} recomputed selections" if not any("not held out" in p for p in problems)
          else "held-out: OVERLAP, see below")
    for p in problems[:50]:
        print("PROBLEM:", p)
    if a.plant:
        rows = run_plants(items, sources, heldout, used)
        for name, caught, message in rows:
            print(f"plant: {name} -> {'caught' if caught else 'MISSED'}: {message}")
        if not all(caught for _, caught, _ in rows):
            problems.append("a planted break was not caught")
        print(f"plants caught: {sum(c for _, c, _ in rows)} of {len(rows)}")
    print(f"INVALID: {len(problems)} problems" if problems else f"VALID: {len(items)} items")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
