from storekit.forms import valid_username


def test_the_whole_name_must_follow_the_rule():
    assert not valid_username("a" * 21) and not valid_username("abc-d") and not valid_username("abc\n")
    assert not valid_username("ann<script>")
