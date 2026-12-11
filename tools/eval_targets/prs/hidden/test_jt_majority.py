import compare

ITEM = dict(id="q1", format="pointwise", category="math")


def run(correct):
    return {"q1": [dict(id="q1", ok=True, mismatch=False, parsed=True, correct=correct, verdict="A")]}


def test_a_tie_is_not_a_majority():
    assert not compare.majority_right(ITEM, {"a": run(True), "b": run(False)})
    assert not compare.majority_right(ITEM, {"a": run(True), "b": run(True), "c": run(False), "d": run(False)})
    assert compare.majority_right(ITEM, {"a": run(True), "b": run(True)})
