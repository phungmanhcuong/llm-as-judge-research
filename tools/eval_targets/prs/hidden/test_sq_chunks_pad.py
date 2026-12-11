from seqkit.chunk import chunks


def test_a_full_last_piece_gets_no_padding():
    assert chunks([1, 2, 3, 4], 2, pad=0) == [[1, 2], [3, 4]]
    assert chunks("abc", 3, pad="-") == [["a", "b", "c"]]
