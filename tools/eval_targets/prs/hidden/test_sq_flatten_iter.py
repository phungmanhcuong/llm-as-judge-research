from seqkit.dedupe import flatten


def test_strings_and_bytes_stay_whole():
    assert flatten(["ab", ["cd", "ef"]]) == ["ab", "cd", "ef"]
    assert flatten([b"xy", [1]]) == [b"xy", 1]
