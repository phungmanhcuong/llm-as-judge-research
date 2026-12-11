import common


def test_the_interval_is_rounded_to_four_decimals():
    assert common.wilson(5, 10) == (0.2366, 0.7634)
    assert common.wilson(1, 3) == (0.0615, 0.7923)
