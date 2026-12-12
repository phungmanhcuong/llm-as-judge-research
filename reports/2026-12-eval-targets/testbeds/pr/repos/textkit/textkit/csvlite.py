"""One CSV line at a time, with double-quote quoting."""

from __future__ import annotations


def split_line(line: str, sep: str = ",") -> list[str]:
    """Split one line. A field in double quotes may hold the separator; two quotes inside it stand for one."""
    fields: list[str] = []
    cur: list[str] = []
    quoted, i = False, 0
    while i < len(line):
        ch = line[i]
        if quoted:
            if ch == '"' and line[i + 1:i + 2] == '"':
                cur.append('"')
                i += 1
            elif ch == '"':
                quoted = False
            else:
                cur.append(ch)
        elif ch == '"':
            quoted = True
        elif ch == sep:
            fields.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    fields.append("".join(cur))
    return fields


def join_line(fields: list, sep: str = ",") -> str:
    """The reverse of split_line. A field is quoted when it holds the separator, a quote or a line break, or when it
    starts or ends with a space."""
    out = []
    for field in fields:
        text = str(field)
        needs_quotes = text != text.strip()
        for ch in (sep, '"', "\n", "\r"):
            if ch in text:
                needs_quotes = True
        out.append('"' + text.replace('"', '""') + '"' if needs_quotes else text)
    return sep.join(out)
