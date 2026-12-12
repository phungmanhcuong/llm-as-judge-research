"""A tiny template: {{name}} is replaced by a value, HTML-escaped by default."""

from __future__ import annotations

import re

_FIELD = re.compile(r"\{\{\s*(\w+)\s*\}\}")
_ESCAPES = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#x27;"}


def escape_html(text: str) -> str:
    return "".join(_ESCAPES.get(ch, ch) for ch in text)


def render(template: str, values: dict, escape: bool = True) -> str:
    """Replace every {{name}} with str(values[name]). A name that is not in values raises KeyError. The values are
    HTML-escaped unless escape=False; the template text itself is trusted and left alone."""
    def fill(m: re.Match) -> str:
        value = str(values[m.group(1)])
        return escape_html(value) if escape else value

    return _FIELD.sub(fill, template)
