import pytest

from seqkit.paginate import page, page_count


def test_page_count_rounds_up():
    assert page_count(10, 5) == 2 and page_count(11, 5) == 3 and page_count(1, 5) == 1
    assert page_count(0, 5) == 0
    with pytest.raises(ValueError):
        page_count(10, 0)


def test_page_slices_the_items():
    items = list(range(1, 8))
    assert page(items, 1, 3) == dict(items=[1, 2, 3], number=1, pages=3, total=7)
    assert page(items, 3, 3)["items"] == [7]
    assert page([], 1, 3) == dict(items=[], number=1, pages=0, total=0)


@pytest.mark.parametrize("number", [0, 4, -1])
def test_page_number_must_exist(number):
    with pytest.raises(ValueError):
        page(list(range(7)), number, 3)
