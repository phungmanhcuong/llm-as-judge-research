"""Build a SELECT statement from parts that may come from a request."""

from __future__ import annotations

import re

_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def ident(name: str) -> str:
    """The name, when it is a plain SQL identifier; anything else is a ValueError. Table and column names cannot be
    bound parameters, so this check is what keeps them from carrying SQL."""
    if not isinstance(name, str) or not _IDENT.fullmatch(name):
        raise ValueError(f"not an identifier: {name!r}")
    return name


def build_select(table: str, columns: list[str] | None = None, where: dict | None = None,
                 limit: int | None = None) -> tuple[str, list]:
    """(sql, params). columns default to *; where is column -> value, joined with AND and compared with '=';
    values and the limit are bound parameters, names go through ident()."""
    cols = ", ".join(ident(c) for c in columns) if columns else "*"
    sql, params = f"SELECT {cols} FROM {ident(table)}", []
    if where:
        sql += " WHERE " + " AND ".join(f"{ident(c)} = ?" for c in where)
        params += list(where.values())
    if limit is not None:
        if not isinstance(limit, int) or limit < 0:
            raise ValueError(f"bad limit: {limit!r}")
        sql += " LIMIT ?"
        params.append(limit)
    return sql, params
