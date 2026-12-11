"""leak_check catches a planted surface cue (positive control) and stays near chance without one."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "eval_targets"))
import et_common as common  # noqa: E402
import leak_check  # noqa: E402


def test_a_planted_word_cue_is_found_and_the_real_testbed_shows_none():
    items = common.load("research")
    leaky = copy.deepcopy(items)
    for it in leaky:  # a word that only faulty items carry
        if it["label"] == "faulty":
            it["content"]["title"] += " (revised)"
    assert leak_check.nb_cv(leaky) > 0.9
    assert 0.35 < leak_check.nb_cv(items) < 0.65
