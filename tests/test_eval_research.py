"""The research-result testbed (tools/eval_targets/research): format, ground truth, and that cheap cues do not solve it.

No network and no model: every judge here is a few lines of Python.
"""

from __future__ import annotations

import importlib.util
import json
import random
import re
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "tools" / "eval_targets" / "research" / "build.py"
TAG = re.compile(r"\[s(\d+)\] ")
NUM = re.compile(r"\d")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def build():
    return _load("eval_research_build", BUILD)


@pytest.fixture(scope="module")
def items(build):
    return build.common.load("research")


def sentences(item: dict) -> dict:
    parts = TAG.split(item["content"]["text"])
    assert parts[0] == ""
    return {f"s{n}": s.strip() for n, s in zip(parts[1::2], parts[2::2])}


def accuracy(items, judge) -> float:
    return sum(judge(it) == it["label"] for it in items) / len(items)


def best_threshold(items, feature) -> float:
    """The best accuracy any cut on one number can reach, in either direction, tuned on the testbed itself."""
    xs = [feature(it) for it in items]
    best = 0.0
    for t in sorted(set(xs)) + [max(xs) + 1]:
        hit = sum((x >= t) == (it["label"] == "faulty") for x, it in zip(xs, items)) / len(items)
        best = max(best, hit, 1 - hit)
    return best


# --- format and balance ----------------------------------------------------------------------------------------------

def test_valid_and_balanced(build, items):
    assert build.common.validate("research", items) == []
    assert len(items) == 150
    assert Counter(i["label"] for i in items) == {"clean": 75, "faulty": 75}
    types = Counter(i["fault_type"] for i in items if i["label"] == "faulty")
    assert set(types) == set(build.common.FAULT_TYPES["research"])
    assert all(12 <= n <= 13 for n in types.values()), types
    for it in items:
        assert set(it["content"]) == {"title", "text", "data"}
        sents = sentences(it)
        assert list(sents) == [f"s{n}" for n in range(1, len(sents) + 1)]
        assert 5 <= len(sents) <= 10, (it["id"], len(sents))
        assert (it["fault_location"] in sents) == (it["label"] == "faulty")
        assert it["source"] == "actual" or it["evidence"]["sources"]


def test_each_family_is_half_clean(items):
    """Where a write-up comes from (which experiment family, literature, actual drafts) must not give the label away."""
    fam = Counter((i["evidence"]["family"], i["label"]) for i in items)
    for f in {k[0] for k in fam}:
        assert abs(fam[(f, "clean")] - fam[(f, "faulty")]) <= 1, (f, fam[(f, "clean")], fam[(f, "faulty")])


def test_actual_items_quote_real_drafts(items):
    actual = [i for i in items if i["source"] == "actual"]
    assert Counter(i["label"] for i in actual) == {"clean": 6, "faulty": 6}
    for it in actual:
        sents = sentences(it)
        for row in it["evidence"]["rows"]:
            path = row["draft_row"].split("#")[0].rsplit(":", 1)[0] if ".md:" in row["draft_row"] else row["draft_row"].split("#")[0]
            draft = (ROOT / path).read_text()
            body = sents[row["sentence"]]
            if path.endswith(".md"):  # "<citation cell>: <result cell>."
                cite, cell = body.split(": ", 1)
                assert cite in draft and cell.rstrip(".") in draft, (it["id"], row)
            else:                     # "<row text> [<row id>]"
                assert json.dumps(body.rsplit(" [", 1)[0], ensure_ascii=False)[1:-1] in draft, (it["id"], row)
        assert (it["label"] == "faulty") == any(r["verdict"] not in ("SUPPORTED", "unchanged through review")
                                                for r in it["evidence"]["rows"])


# --- judges that must and must not work ------------------------------------------------------------------------------

def test_oracle_scores_100(items):
    assert accuracy(items, lambda it: it["label"]) == 1.0


def test_coin_flip_is_near_half(items):
    rng = random.Random(7)
    assert 0.40 <= accuracy(items, lambda it: rng.choice(["clean", "faulty"])) <= 0.60


def test_length_does_not_solve_it(items):
    assert best_threshold(items, lambda it: len(it["content"]["text"])) < 0.70
    assert best_threshold(items, lambda it: len(json.dumps(it["content"]))) < 0.70
    assert best_threshold(items, lambda it: len(sentences(it))) < 0.70
    mean = {lab: sum(len(i["content"]["text"]) for i in items if i["label"] == lab) / 75 for lab in ("clean", "faulty")}
    assert abs(mean["clean"] - mean["faulty"]) / mean["clean"] < 0.10, mean


def test_numbers_do_not_solve_it(items):
    """'Pick the sentence with a number': neither as a label rule nor as a guess of where the error sits."""
    def numeric(it):
        return [k for k, s in sentences(it).items() if NUM.search(s)]

    assert best_threshold(items, lambda it: len(numeric(it))) < 0.70
    assert best_threshold(items, lambda it: len(numeric(it)) / len(sentences(it))) < 0.70
    assert best_threshold(items, lambda it: len(re.findall(r"\d+(?:\.\d+)?", it["content"]["text"]))) < 0.70
    assert best_threshold(items, lambda it: int(bool(NUM.search(list(sentences(it).values())[-1])))) < 0.70
    faulty = [i for i in items if i["label"] == "faulty"]
    guesses = {
        "first sentence with a number": lambda it: numeric(it)[0],
        "last sentence with a number": lambda it: numeric(it)[-1],
        "sentence with the most numbers": lambda it: max(sentences(it).items(),
                                                         key=lambda kv: len(re.findall(r"\d+(?:\.\d+)?", kv[1])))[0],
        "last sentence": lambda it: list(sentences(it))[-1],
    }
    for name, guess in guesses.items():
        hit = sum(guess(it) == it["fault_location"] for it in faulty) / len(faulty)
        assert hit < 0.70, (name, hit)


def test_error_position_varies(items):
    where = Counter(i["fault_location"] for i in items if i["label"] == "faulty")
    assert len(where) >= 6 and max(where.values()) <= 0.3 * 75, where


# --- the build ---------------------------------------------------------------------------------------------------------

def test_rebuild_is_byte_identical(build):
    body, summ = build.dumps(build.build())
    assert body == (build.OUT / "items.jsonl").read_text()
    assert summ == (build.OUT / "summary.json").read_text()
    assert build.dumps(build.build())[0] == body


def test_every_error_is_a_visible_edit(items):
    by_id = {i["id"]: i for i in items}
    for it in (i for i in items if i["label"] == "faulty"):
        edit, sents = it["evidence"]["edit"], sentences(it)
        assert edit["sentence"] == it["fault_location"]
        assert sents[edit["sentence"]] == edit["after"], it["id"]
        assert edit["before"] != edit["after"] and edit["before"] not in it["content"]["text"], it["id"]
        if it["source"] == "simulated":
            restored = it["content"]["text"].replace(edit["after"], edit["before"])
            assert restored != it["content"]["text"]
            ratio = len(edit["after"]) / len(edit["before"])
            assert 0.5 < ratio < 2.0, (it["id"], ratio)
            if it["pair_id"]:
                twin = by_id[it["pair_id"]]
                assert twin["label"] == "clean" and twin["content"]["text"] == restored, it["id"]
                assert twin["content"]["data"] == it["content"]["data"] and twin["pair_id"] is None
    assert sum(1 for i in items if i["pair_id"]) >= 30
    clean_only = sum(1 for i in items if i["label"] == "clean" and i["id"] not in {j["pair_id"] for j in items})
    assert clean_only >= 30


def _numbers(node) -> list:
    if isinstance(node, dict):
        return [x for v in node.values() for x in _numbers(v)]
    if isinstance(node, list):
        return [x for v in node for x in _numbers(v)]
    return [float(node)] if isinstance(node, (int, float)) and not isinstance(node, bool) else []


def _sig(row: dict) -> bool:
    return row["p"] < 0.05 if "p" in row else (row["ci95"][0] > 0 or row["ci95"][1] < 0)


def _ci_p(sentence: str):
    lo, hi = map(float, re.search(r"(?:95% CI|interval from) (-?\d+(?:\.\d+)?) to (-?\d+(?:\.\d+)?)", sentence).groups())
    op, p = re.search(r"p([=<])(\d+(?:\.\d+)?)", sentence).groups()
    return (lo > 0 or hi < 0), float(p) < 0.05 or op == "<"


def test_each_planted_error_contradicts_the_data(items):
    """Per error type: the changed sentence is wrong against `content.data`, and the sentence it replaced was not."""
    seen = Counter()
    for it in (i for i in items if i["label"] == "faulty" and i["source"] == "simulated"):
        edit, data, kind = it["evidence"]["edit"], it["content"]["data"], it["fault_type"]
        lit = it["evidence"]["family"] == "literature"
        seen[kind, lit] += 1
        cited = None
        if lit:
            cite = re.search(r"\[([^\]]+)\]$", edit["after"].rstrip(".")).group(1)
            cited = next(s for s in data["sources"] if s["cite"] == cite)
        if kind == "wrong_number":
            old, new = re.fullmatch(r"(\S+) changed to (\S+)", edit["how"]).groups()
            assert old in edit["before"] and new in edit["after"] and edit["before"].replace(old, new) == edit["after"]
            if lit:
                assert old in cited["statement"] and new not in cited["statement"], it["id"]
            else:
                assert any(abs(float(old) - x) < 1e-9 for x in _numbers(data)), (it["id"], old)
        elif kind == "ci_p_inconsistent":
            a, b = _ci_p(edit["before"]), _ci_p(edit["after"])
            assert a[0] == a[1] and b[0] != b[1], it["id"]
        elif kind == "no_multiple_comparison":
            fails = [r for r in data["rows"] if r["p"] < 0.05 <= r["p_holm"]]
            assert fails and all(r["label"] in edit["after"] for r in fails), it["id"]
            assert "Holm correction over" in edit["before"] and "After Holm" not in edit["after"]
            assert data["multiple_testing"]["tests_in_family"] >= 2
        elif kind == "cherry_picked_subset" and not lit:
            hidden = [r for r in data["rows"] if not _sig(r) and r["label"] not in it["content"]["text"]]
            assert hidden and all(r["label"] in edit["before"] for r in hidden), it["id"]
        elif kind == "citation_mismatch":
            before_cite = re.search(r"\[([^\]]+)\]$", edit["before"].rstrip(".")).group(1)
            if before_cite != cited["cite"]:    # the claim now cites another source of the list
                assert edit["before"].replace(f"[{before_cite}]", f"[{cited['cite']}]") == edit["after"]
            else:                               # same source, the claim says something its statement does not
                assert edit["before"].rsplit(" [", 1)[0] != edit["after"].rsplit(" [", 1)[0]
        else:
            assert kind in ("overclaim", "cherry_picked_subset")
    assert seen["citation_mismatch", True] == 11 and seen["ci_p_inconsistent", False] == 12


def test_clean_experiment_rows_restate_the_data(build, items):
    """A clean write-up of an experiment table states each row's estimate exactly as the data has it."""
    checked = 0
    for it in (i for i in items if i["source"] == "simulated" and i["evidence"]["family"] != "literature"):
        text = it["content"]["text"]
        if it["label"] == "faulty":
            text = text.replace(it["evidence"]["edit"]["after"], it["evidence"]["edit"]["before"])
        for row in it["content"]["data"]["rows"]:
            for s in TAG.split(text)[2::2]:
                if s.lower().startswith((row["label"].lower() + ":", "for " + row["label"].lower() + ",",
                                         row["label"].lower() + " gave")):
                    nums = [float(x) for x in re.findall(r"(?<![\w/.])[+-]?\d+\.\d+", s)]
                    assert any(abs(x - row["estimate"]) < 1e-9 for x in nums), (it["id"], row["label"], s)
                    if "ci95" in row and ("CI" in s or "interval" in s):
                        assert all(any(abs(x - b) < 1e-9 for x in nums) for b in row["ci95"]), (it["id"], s)
                    checked += 1
    assert checked > 200
