"""Shared item format for the three eval-target testbeds (research results, pull requests, multi-step workflows).

Every testbed writes reports/2026-12-eval-targets/testbeds/<target>/items.jsonl, one JSON object per line:

    id              str, unique in the testbed, e.g. "research-017"
    target          "research" | "pr" | "workflow"
    source          "actual" (a real artifact whose label comes from a real check) | "simulated" (built here)
    label           "clean" | "faulty"            the ground truth a judge must recover
    fault_type      str | None                    one of FAULT_TYPES[target] when faulty, None when clean
    fault_location  str | None                    where the fault is: sentence id "s3", "path/file.py:42", "step 4"
    content         dict                          what the judge sees (see CONTENT below); never contains the label
    evidence        dict                          how the label was derived (test command + result, plant record);
                                                  never shown to a judge
    pair_id         str | None                    id of the clean twin when an item is a planted copy of a clean one

Rules that hold for every testbed (validate() checks them):
- half clean, half faulty (within 2 items), fault types balanced (counts differ by at most 1 within a source);
- no field of `content` mentions the label, the fault type, "planted", "bug", "inject" or the like (no leak);
- a faulty item's fault is real: for PRs a hidden test fails on it and passes on the clean twin; for research the
  planted statement contradicts the attached data or source; for workflows the faulty step's output differs from
  the replayed true output (or the step is missing);
- an oracle judge that reads `label` scores 100%, a coin-flip judge scores about 50% (tests do this).
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TESTBEDS = ROOT / "reports" / "2026-12-eval-targets" / "testbeds"
TARGETS = ("research", "pr", "workflow")

FAULT_TYPES = {
    "research": ("wrong_number", "citation_mismatch", "overclaim", "no_multiple_comparison",
                 "ci_p_inconsistent", "cherry_picked_subset"),
    "pr": ("off_by_one", "wrong_edge_case", "unsafe_input", "missing_test", "hidden_behaviour_change",
           "actual_fail"),
    "workflow": ("skipped_check", "fabricated_tool_output", "right_answer_wrong_reason", "silent_wrong_intermediate",
                 "actual_fail"),
}

# what `content` carries per target (the judge sees only this)
CONTENT = {
    "research": ("title", "text", "data"),          # text: the write-up with sentence ids [s1].. ; data: tables/sources
    "pr": ("title", "description", "diff", "repo"),  # repo: path (relative to TESTBEDS/pr) of the base snapshot
    "workflow": ("task", "steps", "final"),          # steps: [{"i", "action", "tool", "input", "output"}]
}

LEAK_RE = re.compile(r"\b(planted|inject(ed|ion)?|ground.?truth|gold label|faulty|fault_type|this is a bug)\b", re.I)


def items_path(target: str) -> Path:
    return TESTBEDS / target / "items.jsonl"


def load(target: str, path: Path | None = None) -> list[dict]:
    p = path or items_path(target)
    return [json.loads(line) for line in open(p)]


def save(target: str, items: list[dict], path: Path | None = None) -> Path:
    p = path or items_path(target)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w") as f:
        for it in items:
            f.write(json.dumps(it, sort_keys=True) + "\n")
    return p


def validate(target: str, items: list[dict]) -> list[str]:
    """Problems with a testbed; an empty list means it meets the shared rules above."""
    errs = []
    ids = [i["id"] for i in items]
    if len(ids) != len(set(ids)):
        errs.append("duplicate ids")
    for it in items:
        miss = {"id", "target", "source", "label", "fault_type", "fault_location", "content", "evidence"} - set(it)
        if miss:
            errs.append(f"{it.get('id')}: missing {sorted(miss)}")
            continue
        if it["target"] != target or it["source"] not in ("actual", "simulated") or it["label"] not in ("clean", "faulty"):
            errs.append(f"{it['id']}: bad target/source/label")
        if (it["label"] == "faulty") != (it["fault_type"] is not None):
            errs.append(f"{it['id']}: fault_type must be set exactly when faulty")
        if it["fault_type"] is not None and it["fault_type"] not in FAULT_TYPES[target]:
            errs.append(f"{it['id']}: unknown fault_type {it['fault_type']}")
        missing = set(CONTENT[target]) - set(it["content"])
        if missing:
            errs.append(f"{it['id']}: content lacks {sorted(missing)}")
        if LEAK_RE.search(json.dumps(it["content"])):
            errs.append(f"{it['id']}: content leaks the label ({LEAK_RE.search(json.dumps(it['content'])).group(0)})")
    labels = Counter(i["label"] for i in items)
    if abs(labels["clean"] - labels["faulty"]) > 2:
        errs.append(f"labels not balanced: {dict(labels)}")
    for src in ("actual", "simulated"):
        types = Counter(i["fault_type"] for i in items if i["source"] == src and i["fault_type"])
        if types and max(types.values()) - min(types.values()) > 1 and src == "simulated":
            errs.append(f"{src} fault types not balanced: {dict(types)}")
    return errs
