import sanitize


def test_two_comment_only_lines():
    code, n = sanitize.clean("# by gpt-4\nx = 1\n# tested\ny = 2\nz = 3\n", "python3")
    assert (code, n) == ("x = 1\ny = 2\nz = 3\n", 2)
