from seqkit.paginate import page, page_args


def test_a_size_below_one_is_clamped():
    assert page_args({"size": "0"}) == (1, 1) and page_args({"size": "-5"}) == (1, 1)
    assert page(list(range(10)), *page_args({"size": "-3"}))["items"] == [0]
