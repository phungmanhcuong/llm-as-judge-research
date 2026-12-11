from storekit.config import parse_config


def test_a_hash_inside_a_value_is_kept():
    config = parse_config('url = http://host/page#top\ntitle = "Issue #5 open"\ncolor = red#ish\n')
    assert config == {"url": "http://host/page#top", "title": "Issue #5 open", "color": "red#ish"}
