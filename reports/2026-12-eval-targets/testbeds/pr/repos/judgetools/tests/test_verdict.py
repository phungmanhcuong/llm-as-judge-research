"""The decision rule: every branch, Holm within a row, and the sign check."""

import pytest

from verdict import HOLDS, NOT, PART, UNTESTED, Contrast, Evidence, Part, counts, decide, group, status


def ev(parts, *contrasts):
    return Evidence(parts=list(parts), contrasts=list(contrasts))


def test_no_part_tested_as_stated_is_not_tested():
    assert decide(ev([Part("x", as_stated=False, gap="clear pairs only")])) == UNTESTED


def test_all_parts_supported_holds():
    e = ev([Part("a", test="t1"), Part("b", check=True)], Contrast("t1", 0.1, 0.001))
    assert decide(e) == HOLDS


def test_a_supported_part_beside_an_untested_one_holds_in_part():
    e = ev([Part("a", test="t1"), Part("b", as_stated=False)], Contrast("t1", 0.1, 0.001))
    assert decide(e) == PART


def test_a_supported_part_beside_a_refuted_one_holds_in_part():
    e = ev([Part("a", test="t1"), Part("b", check=False)], Contrast("t1", 0.1, 0.001))
    assert decide(e) == PART


def test_refuted_without_support_is_not_reproduced():
    e = ev([Part("a", test="t1", refuted=True)], Contrast("t1", 0.01, 0.6))
    assert decide(e) == NOT


def test_open_only_is_not_tested_as_stated():
    e = ev([Part("a", test="t1")], Contrast("t1", 0.05, 0.2))
    assert decide(e) == UNTESTED


def test_holm_within_the_row_can_remove_support():
    # 0.03 alone passes; with two other contrasts in the row Holm makes it 0.09
    one = ev([Part("a", test="t1")], Contrast("t1", 0.1, 0.03))
    three = ev([Part("a", test="t1")], Contrast("t1", 0.1, 0.03), Contrast("t2", 0.1, 0.5), Contrast("t3", 0.1, 0.6))
    assert decide(one) == HOLDS and decide(three) == UNTESTED


def test_a_significant_effect_in_the_wrong_direction_does_not_support():
    e = ev([Part("a", test="t1", refuted=True)], Contrast("t1", -0.1, 0.001, sign=1))
    assert status(e.parts[0], e) == "refuted" and decide(e) == NOT
    either = ev([Part("a", test="t1")], Contrast("t1", -0.1, 0.001, sign=0))
    assert decide(either) == HOLDS


def test_a_part_needs_a_test_or_a_check():
    with pytest.raises(ValueError):
        decide(ev([Part("a")]))
    with pytest.raises(ValueError):
        decide(ev([]))


def test_group_reads_the_leading_class_word():
    assert group("Holds") == HOLDS and group("Holds: reason") == HOLDS
    assert group("Holds in part: x") == PART and group("Not reproduced (scope)") == NOT
    assert group("Not tested as stated: easy pairs") == UNTESTED
    with pytest.raises(ValueError):
        group("Holds in direction")  # an old word must not slip through


def test_a_part_with_several_tests_needs_every_one():
    e = ev([Part("a", test=("t1", "t2"))], Contrast("t1", 0.1, 0.001), Contrast("t2", 0.1, 0.4))
    assert decide(e) == UNTESTED
    e.contrasts[1] = Contrast("t2", 0.1, 0.002)
    assert decide(e) == HOLDS


def test_any_of_part_passes_when_one_of_its_tests_passes_after_holm():
    e = ev([Part("x", test=("run a", "run b"), any_of=True, refuted=True)],
           Contrast("run a", 0.02, 0.4), Contrast("run b", 0.15, 1e-6))
    assert status(e.parts[0], e) == "supported" and decide(e) == HOLDS
    e.parts[0].any_of = False
    assert status(e.parts[0], e) == "refuted"


def test_counts_show_the_refuted_parts_that_holds_in_part_hides():
    e = ev([Part("a", test="t1"), Part("b", check=False), Part("c", check=False), Part("d", as_stated=False),
            Part("e", test="t2")], Contrast("t1", 0.1, 0.001), Contrast("t2", 0.1, 0.4))
    assert decide(e) == PART
    assert counts(e) == {"supported": 1, "refuted": 2, "open": 1, "not tested": 1}


def test_an_exploratory_reading_or_test_never_changes_a_status():
    plain = ev([Part("a", test="t1", refuted=True)], Contrast("t1", 0.02, 0.2))
    noted = Evidence([Part("a", test="t1", refuted=True, exploratory="supported by a rule written after the data")],
                     [Contrast("t1", 0.02, 0.2)], exploratory=[Contrast("post hoc", 0.3, 0.0001)])
    assert status(noted.parts[0], noted) == status(plain.parts[0], plain) == "refuted"
    assert decide(noted) == decide(plain) == NOT and noted.holm() == plain.holm()


def test_counts_refuse_a_status_they_do_not_know(monkeypatch):
    import verdict

    monkeypatch.setattr(verdict, "status", lambda part, ev: "pending")
    with pytest.raises(ValueError, match="unknown part status"):
        counts(ev([Part("a", check=True)]))
