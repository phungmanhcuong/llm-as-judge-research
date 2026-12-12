"""Word wrapping, truncation and indentation of plain text."""

from __future__ import annotations


def wrap(text: str, width: int) -> list[str]:
    """Greedy word wrap: lines of at most `width` characters; a longer word gets a line of its own."""
    if width < 1:
        raise ValueError("width must be at least 1")
    lines: list[str] = []
    current: list[str] = []
    for word in text.split():
        if current and len(" ".join(current + [word])) > width:
            lines.append(" ".join(current))
            current = []
        current.append(word)
    if current:
        lines.append(" ".join(current))
    return lines


def truncate(text: str, width: int, ellipsis: str = "...") -> str:
    """The text cut to at most `width` characters; a cut text ends with the ellipsis."""
    if width < len(ellipsis):
        raise ValueError("width is smaller than the ellipsis")
    if len(text) <= width:
        return text
    cut = width - len(ellipsis)
    return text[:cut] + ellipsis


def indent(text: str, prefix: str) -> str:
    """Put the prefix before every line that is not blank."""
    out = []
    for line in text.split("\n"):
        if line.strip():
            out.append(prefix + line)
        else:
            out.append(line)
    return "\n".join(out)
