import pytest

from seqkit.chunk import chunks, windows


def test_chunks_cut_consecutive_pieces():
    assert chunks([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    assert chunks([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]
    assert chunks("abcde", 3) == [["a", "b", "c"], ["d", "e"]]
    assert chunks([], 3) == [] and chunks([1], 5) == [[1]]


def test_windows_slide_by_one():
    assert windows([1, 2, 3, 4], 2) == [[1, 2], [2, 3], [3, 4]]
    assert windows([1, 2, 3], 3) == [[1, 2, 3]] and windows([1, 2], 3) == []


@pytest.mark.parametrize("f", [chunks, windows])
def test_piece_size_must_be_positive(f):
    with pytest.raises(ValueError):
        f([1, 2], 0)
