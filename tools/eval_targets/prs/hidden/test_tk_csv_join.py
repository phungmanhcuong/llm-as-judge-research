from textkit.csvlite import join_line


def test_a_field_with_a_line_break_is_quoted():
    assert join_line(["a\nb", "c"]) == '"a\nb",c'
    assert join_line(["x", "one\r\ntwo"]) == 'x,"one\r\ntwo"'
