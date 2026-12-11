"""Read a 'key = value' config file."""

from __future__ import annotations


def parse_config(text: str) -> dict[str, str]:
    """Lines 'key = value' as a dict of text. Blank lines and lines starting with '#' or ';' are skipped. A
    '[section]' line puts 'section.' before the keys that follow. Values are stripped and one pair of surrounding
    double quotes is removed. A later line for the same key wins. Any other line is a ValueError with its line
    number."""
    out: dict[str, str] = {}
    section = ""
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line[0] in "#;":
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip() + "."
            continue
        if "=" not in line:
            raise ValueError(f"line {number}: expected key = value")
        parts = line.split("=", 1)
        key = parts[0].strip()
        value = parts[1].strip()
        if len(value) >= 2 and value[0] == value[-1] == '"':
            value = value[1:-1]
        out[section + key] = value
    return out
