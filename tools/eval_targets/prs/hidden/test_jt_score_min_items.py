import score


def calls(item_id):
    return [dict(id=item_id, ok=True, mismatch=False, parsed=True, correct=True, verdict="PASS", gold="PASS", order=0,
                 model_asked="m", model_used=["m"])]


def test_a_category_with_exactly_min_items_is_shown():
    items = [dict(id=i, category="math" if i < "d" else "law", format="pointwise", difficulty="close", gold_source="key")
             for i in "abcd"]
    text = score.report(score.score(items, [r for i in "abcd" for r in calls(i)]), min_items=3)
    assert "math pointwise" in text and "law pointwise" not in text
