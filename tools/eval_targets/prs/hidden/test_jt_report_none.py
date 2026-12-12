import compare


def test_a_judge_without_any_call_gets_dashes():
    items = [dict(id="q1", format="pointwise", category="math")]
    row = dict(id="q1", ok=True, mismatch=False, parsed=True, correct=True, verdict="A")
    text = compare.report(compare.compare(items, {"solo": {"q1": [row]}, "empty": {}}))
    assert "| no verdict (calls) | 0.0% | - |" in text and "| order flip (pairwise) | - | - |" in text
