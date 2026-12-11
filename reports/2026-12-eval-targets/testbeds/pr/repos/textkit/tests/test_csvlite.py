from textkit.csvlite import join_line, split_line


def test_split_line_plain_and_quoted():
    assert split_line("a,b,c") == ["a", "b", "c"]
    assert split_line('a,"b,c",d') == ["a", "b,c", "d"]
    assert split_line('"say ""hi""",x') == ['say "hi"', "x"]
    assert split_line("a;b", sep=";") == ["a", "b"]


def test_split_line_keeps_empty_fields():
    assert split_line("a,,c") == ["a", "", "c"]
    assert split_line("") == [""] and split_line("a,") == ["a", ""]


def test_join_line_quotes_only_when_needed():
    assert join_line(["a", "b c", 3]) == "a,b c,3"
    assert join_line(["a,b", 'say "hi"']) == '"a,b","say ""hi"""'
    assert join_line([" padded "]) == '" padded "'


def test_join_and_split_round_trip():
    fields = ["plain", "with,comma", 'with "quote"', "", " space"]
    assert split_line(join_line(fields)) == fields
