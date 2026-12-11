"""tools/golden/compare.py: a missing verdict counts as wrong (strict); shared keeps only items every judge answered."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "golden"))
import compare  # noqa: E402

ITEMS = [dict(id="p1", format="pairwise", category="math"), dict(id="p2", format="pairwise", category="math"),
         dict(id="q1", format="pointwise", category="math")]


def row(i, correct=True, ok=True, verdict="A"):
    return dict(id=i, ok=ok, mismatch=False, parsed=ok, correct=correct and ok, verdict=verdict)


def test_strict_counts_no_verdict_as_wrong_and_shared_drops_the_item():
    full = {"p1": [row("p1"), row("p1", verdict="B")], "p2": [row("p2"), row("p2", verdict="B")], "q1": [row("q1")]}
    gaps = {"p1": [row("p1"), row("p1", ok=False)], "p2": [row("p2"), row("p2", correct=False, verdict="A")],
            "q1": [row("q1", ok=False)]}
    s = compare.compare(ITEMS, {"full": full, "gaps": gaps})
    assert s["strict pairwise"]["gaps"]["accuracy"] == 0.5 and s["strict pointwise"]["gaps"]["accuracy"] == 0.0
    assert s["shared_items"] == 1 and s["shared pairwise"]["gaps"]["accuracy"] == 0.5
    assert s["judges"]["gaps"]["no_verdict"] == 0.4 and s["judges"]["gaps"]["order_flip"] == 1.0
    assert s["judges"]["full"]["order_flip"] == 0.0 and s["strict pairwise"]["full"]["accuracy"] == 1.0
