"""A string key-value table in SQLite."""

from __future__ import annotations

import sqlite3


class KVStore:
    """Keys and values are text. Every statement passes its values as bound parameters, never inside the SQL."""

    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT NOT NULL)")

    def put(self, key: str, value: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)", (key, value))
        self.db.commit()

    def get(self, key: str, default: str | None = None) -> str | None:
        row = self.db.execute("SELECT value FROM kv WHERE key = ?", (key,)).fetchone()
        return row[0] if row else default

    def delete(self, key: str) -> bool:
        """True when the key was there."""
        cur = self.db.execute("DELETE FROM kv WHERE key = ?", (key,))
        self.db.commit()
        return cur.rowcount > 0

    def keys(self) -> list[str]:
        return [row[0] for row in self.db.execute("SELECT key FROM kv ORDER BY key")]

    def __len__(self) -> int:
        return self.db.execute("SELECT COUNT(*) FROM kv").fetchone()[0]
