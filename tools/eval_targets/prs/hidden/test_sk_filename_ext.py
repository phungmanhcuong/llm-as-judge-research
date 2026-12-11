from storekit.paths import sanitize_filename


def test_a_long_tail_after_the_last_dot_is_not_an_extension():
    assert sanitize_filename("report.final_version_two", max_len=10) == "report.fin"
    name = sanitize_filename("a" * 50 + "." + "b" * 200)
    assert len(name) == 100 and not name.startswith(".")
