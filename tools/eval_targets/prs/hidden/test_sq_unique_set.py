from seqkit.dedupe import unique


def test_items_that_cannot_be_hashed():
    assert unique([[1], [1], [2]]) == [[1], [2]]
    assert unique([{"a": 1}, {"a": 1}, {"b": 2}]) == [{"a": 1}, {"b": 2}]
    assert unique(["ab", "ba", "cd"], key=sorted) == ["ab", "cd"]
