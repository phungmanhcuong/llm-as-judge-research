from seqkit.paginate import window


def test_the_last_page_is_listed():
    assert window(10, 10) == [8, 9, 10] and window(9, 10) == [7, 8, 9, 10]
    assert window(1, 1) == [1] and window(3, 4, radius=5) == [1, 2, 3, 4]
