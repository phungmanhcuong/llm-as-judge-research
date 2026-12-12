import score


def call(item_id, order):
    return dict(id=item_id, ok=True, mismatch=False, parsed=True, correct=True, verdict="A", order=order)


def test_calls_of_an_item_need_not_be_neighbours():
    rows = [call("a", 0), call("b", 0), call("a", 1), call("b", 1)]
    assert {k: [c["order"] for c in v] for k, v in score.per_item(rows).items()} == {"a": [0, 1], "b": [0, 1]}
