"""A plain text table."""

from __future__ import annotations


def _text(cell) -> str:
    return "" if cell is None else str(cell)


def render(rows: list[list], headers: list[str]) -> str:
    """Columns padded to their widest cell, ' | ' between columns, a rule under the header, no trailing spaces.
    Every row must have one cell per header."""
    for row in rows:
        if len(row) != len(headers):
            raise ValueError(f"{len(row)} cells under {len(headers)} headers")
    cells = [[_text(c) for c in row] for row in [headers] + rows]
    widths = [max(len(row[i]) for row in cells) for i in range(len(headers))]
    lines = [" | ".join(c.ljust(w) for c, w in zip(row, widths)).rstrip() for row in cells]
    lines.insert(1, "-+-".join("-" * w for w in widths))
    return "\n".join(lines)
