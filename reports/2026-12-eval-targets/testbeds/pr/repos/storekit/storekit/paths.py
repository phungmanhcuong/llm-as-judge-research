"""File paths and names that come from users."""

from __future__ import annotations

import os
import re

_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_join(root: str, *parts: str) -> str:
    """Join the parts under root and return the absolute path. The result is always root itself or inside it: an
    absolute part, or '..' that climbs out of root, is a ValueError."""
    root = os.path.abspath(root)
    path = os.path.abspath(os.path.join(root, *parts))
    if path != root and not path.startswith(root + os.sep):
        raise ValueError(f"path leaves the root: {os.path.join(*parts)!r}")
    return path


def sanitize_filename(name: str, max_len: int = 100) -> str:
    """A name an upload can be stored under: the base name only, every run of characters other than letters,
    digits, '.', '_' and '-' becomes '_', no leading dots, at most max_len characters; 'file' when nothing is
    left."""
    name = name.replace("\\", "/").rsplit("/", 1)[-1]
    name = _UNSAFE.sub("_", name).lstrip(".")
    name = name[:max_len]
    return name or "file"
