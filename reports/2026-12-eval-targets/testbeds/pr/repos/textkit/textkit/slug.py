"""Slugs and letter case of names and titles."""

from __future__ import annotations

import re


def slugify(text: str) -> str:
    """Lower-case words joined by hyphens: every run of characters other than a-z and 0-9 becomes one hyphen."""
    out = re.sub(r"[^a-z0-9]+", "-", text.lower())
    return out.strip("-")


def title_case(text: str) -> str:
    """Capitalise the first letter of every word; the other letters stay as they are."""
    return " ".join(word[:1].upper() + word[1:] for word in text.split())


def snake_case(name: str) -> str:
    """camelCase, PascalCase or spaced words to snake_case."""
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    return re.sub(r"[^a-zA-Z0-9]+", "_", spaced).strip("_").lower()
