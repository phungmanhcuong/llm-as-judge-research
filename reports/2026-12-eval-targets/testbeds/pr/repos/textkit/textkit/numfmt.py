"""Numbers as text: digit groups and byte sizes."""

from __future__ import annotations

BYTE_UNITS = ("B", "KiB", "MiB", "GiB")


def group_digits(n: int, sep: str = ",") -> str:
    """1234567 -> '1,234,567'; the sign stays in front."""
    sign, digits = ("-" if n < 0 else ""), str(abs(n))
    groups: list[str] = []
    while digits:
        groups.insert(0, digits[-3:])
        digits = digits[:-3]
    return sign + sep.join(groups)


def format_bytes(n: int) -> str:
    """1536 -> '1.5 KiB': binary units with one decimal; below 1024 the plain count, '512 B'."""
    if n < 0:
        raise ValueError("a size must not be negative")
    size, unit = float(n), BYTE_UNITS[0]
    for unit in BYTE_UNITS:
        if size < 1024 or unit == BYTE_UNITS[-1]:
            break
        size /= 1024
    return f"{n} B" if unit == "B" else f"{size:.1f} {unit}"
