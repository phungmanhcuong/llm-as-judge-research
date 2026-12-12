from textkit.numfmt import ordinal


def test_numbers_ending_in_11_12_13_take_th():
    assert [ordinal(n) for n in (111, 112, 113, 1011, 212)] == ["111th", "112th", "113th", "1011th", "212th"]
