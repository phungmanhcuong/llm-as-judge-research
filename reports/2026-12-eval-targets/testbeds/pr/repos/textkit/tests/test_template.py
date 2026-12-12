import pytest

from textkit.template import escape_html, render


def test_render_fills_the_fields():
    assert render("Hi {{name}}, you have {{ n }} messages", {"name": "Ann", "n": 3}) == "Hi Ann, you have 3 messages"
    assert render("no fields", {}) == "no fields"


def test_render_escapes_values_but_not_the_template():
    assert render("<b>{{x}}</b>", {"x": "<script>"}) == "<b>&lt;script&gt;</b>"
    assert render("{{x}}", {"x": "a & b"}, escape=False) == "a & b"


def test_a_missing_name_is_an_error():
    with pytest.raises(KeyError):
        render("{{missing}}", {"other": 1})


def test_escape_html_covers_quotes():
    assert escape_html("\"it's\" <&>") == "&quot;it&#x27;s&quot; &lt;&amp;&gt;"
