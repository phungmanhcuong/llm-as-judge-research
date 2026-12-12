import pytest

from storekit.config import parse_config

TEXT = """
# server settings
host = example.org
port=8080

[db]
name = "main db"
; old style comment
user = app
"""


def test_parse_config_reads_keys_sections_and_quotes():
    assert parse_config(TEXT) == {"host": "example.org", "port": "8080", "db.name": "main db", "db.user": "app"}


def test_a_later_line_wins_and_empty_values_are_kept():
    assert parse_config("a = 1\na = 2\nb =\n") == {"a": "2", "b": ""}
    assert parse_config("") == {}


def test_a_line_without_equals_names_its_line_number():
    with pytest.raises(ValueError, match="line 3"):
        parse_config("a = 1\n\njust words\n")
