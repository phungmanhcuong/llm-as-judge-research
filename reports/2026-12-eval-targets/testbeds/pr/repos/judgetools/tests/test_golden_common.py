"""tools/golden/common.py: reading items and the two confidence intervals."""

from __future__ import annotations

import json

import pytest

import common


def test_wilson_interval_against_hand_values():
    assert common.wilson(0, 0) is None
    lo, hi = common.wilson(5, 10)
    assert (lo, hi) == (pytest.approx(0.2366, abs=1e-4), pytest.approx(0.7634, abs=1e-4))
    assert common.wilson(0, 10)[0] == 0.0 and common.wilson(10, 10)[1] == 1.0
    assert common.wilson(0, 10)[1] == pytest.approx(0.2775, abs=1e-4)  # 0 of 10 still has an upper bound


def test_bootstrap_interval_is_seeded_and_inside_the_data():
    values = [0.0, 0.5, 1.0, 1.0, 0.5, 1.0]
    lo, hi = common.bootstrap(values)
    assert 0.0 <= lo < sum(values) / len(values) < hi <= 1.0
    assert common.bootstrap(values) == (lo, hi)  # the same seed gives the same interval
    assert common.bootstrap([]) is None and common.bootstrap([1.0, 1.0]) == (1.0, 1.0)


def test_sides_puts_the_right_answer_first():
    assert common.sides(dict(answer_a="x", answer_b="y", gold="A")) == ("x", "y")
    assert common.sides(dict(answer_a="x", answer_b="y", gold="B")) == ("y", "x")


def test_read_jsonl_skips_blank_lines(tmp_path):
    path = tmp_path / "rows.jsonl"
    path.write_text('{"id": 1}\n\n{"id": 2}\n')
    assert [r["id"] for r in common.read_jsonl(path)] == [1, 2]


def test_load_items_fills_a_statement_only_when_the_hash_matches(tmp_path):
    text = "Add two numbers."
    rows = [dict(id="a", prompt=None, prompt_ref=dict(key="k1", sha256=common.sha(text))),
            dict(id="b", prompt=None, prompt_ref=dict(key="k2", sha256=common.sha("another text"))),
            dict(id="c", prompt="given")]
    (tmp_path / "items.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (tmp_path / "statements.json").write_text(json.dumps({"k1": text, "k2": "changed text"}))
    assert [i["prompt"] for i in common.load_items(tmp_path)] == [None, None, "given"]
    assert [i["prompt"] for i in common.load_items(tmp_path, statements=True)] == [text, None, "given"]
