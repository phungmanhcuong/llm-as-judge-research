import pytest

from storekit.query import build_select


@pytest.mark.parametrize("order_by", ["name; DROP TABLE users", "name, (SELECT password FROM users LIMIT 1)",
                                      "name DESC", "--name", "1"])
def test_order_by_must_be_an_identifier(order_by):
    with pytest.raises(ValueError):
        build_select("users", order_by=order_by)
