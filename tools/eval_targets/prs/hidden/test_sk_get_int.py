from storekit.config import get_int


def test_both_ends_of_the_range_are_allowed():
    assert get_int({"port": "65535"}, "port", 80, 1, 65535) == 65535
    assert get_int({"port": "1"}, "port", 80, 1, 65535) == 1 and get_int({"retries": "0"}, "retries", 3, 0, 10) == 0
