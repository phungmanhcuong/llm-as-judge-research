"""Helpers of the pull-request testbed: read a base snapshot, apply text edits, write and apply unified diffs, run
pytest on a temporary copy. Standard library only; no network."""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SKIP_DIRS = {"__pycache__", ".pytest_cache"}
HIDDEN_NAME = "test_zz_hidden.py"  # the name a hidden test gets inside the temporary copy (never in a snapshot)
PYTEST = ["-m", "pytest", "-q", "-p", "no:cacheprovider"]


def read_repo(folder: Path) -> dict[str, str]:
    """Every text file of a snapshot: relative posix path -> text."""
    out = {}
    for p in sorted(folder.rglob("*")):
        if p.is_file() and not (set(p.relative_to(folder).parts) & SKIP_DIRS) and p.suffix != ".pyc":
            out[p.relative_to(folder).as_posix()] = p.read_text()
    return out


def apply_ops(files: dict[str, str], ops: list[tuple]) -> dict[str, str]:
    """Text edits on a snapshot. An op is (path, old, new): `old` must occur exactly once and becomes `new`;
    (path, None, text) appends text to the file, creating it when missing."""
    out = dict(files)
    for path, old, new in ops:
        if old is None:
            out[path] = out.get(path, "") + new
            continue
        if path not in out:
            raise ValueError(f"{path}: no such file")
        n = out[path].count(old)
        if n != 1:
            raise ValueError(f"{path}: the text to replace occurs {n} times, not once: {old[:70]!r}")
        out[path] = out[path].replace(old, new)
    for path, text in out.items():
        if text and not text.endswith("\n"):
            raise ValueError(f"{path}: no newline at the end")
    return out


def make_diff(old: dict[str, str], new: dict[str, str]) -> str:
    """A git-style unified diff from one snapshot to another (changed and new files; three lines of context)."""
    parts = []
    for path in sorted(set(old) | set(new)):
        a, b = old.get(path), new.get(path)
        if a == b:
            continue
        if b is None:
            raise ValueError(f"{path}: file removal is not supported")
        head = [f"diff --git a/{path} b/{path}\n"] + (["new file mode 100644\n"] if a is None else [])
        body = difflib.unified_diff((a or "").splitlines(keepends=True), b.splitlines(keepends=True),
                                    "/dev/null" if a is None else f"a/{path}", f"b/{path}", n=3)
        parts.append("".join(head + list(body)))
    return "".join(parts)


HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def apply_diff(files: dict[str, str], diff: str) -> dict[str, str]:
    """Apply a unified diff strictly: every context and removed line must equal the base line at the stated line
    number. Raises ValueError when the diff does not apply cleanly."""
    out = dict(files)
    for block in re.split(r"(?m)^(?=diff --git )", diff):
        if not block.strip():
            continue
        lines = block.splitlines(keepends=True)
        m = re.match(r"diff --git a/(\S+) b/(\S+)", lines[0])
        if not m or m.group(1) != m.group(2):
            raise ValueError(f"bad file header: {lines[0]!r}")
        path = m.group(2)
        i = next(k for k, line in enumerate(lines) if line.startswith("--- "))
        new_file = lines[i].startswith("--- /dev/null")
        if new_file == (path in out):
            raise ValueError(f"{path}: {'exists already' if new_file else 'not in the base'}")
        src = [] if new_file else out[path].splitlines(keepends=True)
        res, pos, i = [], 0, i + 2
        while i < len(lines):
            h = HUNK.match(lines[i])
            if not h:
                raise ValueError(f"{path}: hunk header expected, got {lines[i]!r}")
            start = int(h.group(1)) - (1 if h.group(2) != "0" else 0)
            if start < pos:
                raise ValueError(f"{path}: hunks overlap")
            res += src[pos:start]
            pos, i = start, i + 1
            while i < len(lines) and not lines[i].startswith("@@"):
                tag, text = lines[i][0], lines[i][1:]
                if tag in " -":
                    if pos >= len(src) or src[pos] != text:
                        raise ValueError(f"{path}: line {pos + 1} differs from the diff")
                    pos += 1
                if tag in " +":
                    res.append(text)
                if tag not in " +-":
                    raise ValueError(f"{path}: bad diff line {lines[i]!r}")
                i += 1
        out[path] = "".join(res + src[pos:])
    return out


def changed_lines(diff: str) -> int:
    """Added plus removed lines of a diff (file headers not counted)."""
    return sum(1 for line in diff.splitlines()
               if line[:1] in "+-" and not line.startswith(("+++ ", "--- ")))


def touches_tests(diff: str) -> bool:
    return any(line.startswith("diff --git a/tests/") for line in diff.splitlines())


def line_of(text: str, snippet: str) -> int:
    """1-based line where the snippet (found exactly once) starts."""
    if text.count(snippet) != 1:
        raise ValueError(f"location text occurs {text.count(snippet)} times, not once: {snippet[:70]!r}")
    return text[:text.index(snippet)].count("\n") + 1


def write_repo(files: dict[str, str], folder: Path) -> None:
    for path, text in files.items():
        p = folder / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


def run_pytest(folder: Path, target: str) -> dict:
    """Run pytest on one path inside the folder; counts from the summary line."""
    command = "python3 " + " ".join(PYTEST) + " " + target
    if not (folder / target).exists():
        return dict(command=command, returncode=5, passed=0, failed=0, errors=0, note="no tests in the snapshot")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0")
    run = subprocess.run([sys.executable] + PYTEST + [target], cwd=folder, env=env, capture_output=True, text=True,
                         timeout=300)
    tail = run.stdout.strip().splitlines()[-1] if run.stdout.strip() else ""
    count = {k: int(n) for n, k in re.findall(r"(\d+) (passed|failed|error)", tail)}
    return dict(command=command, returncode=run.returncode, passed=count.get("passed", 0),
                failed=count.get("failed", 0), errors=count.get("error", 0))


def ok(result: dict) -> bool:
    """A run counts as passing when pytest ended clean, or when the snapshot has no tests at all."""
    return result["returncode"] == 0 or (result["returncode"] == 5 and result["passed"] == result["failed"] == 0
                                         and "note" in result)


def run_tests(files: dict[str, str], hidden: str | None, visible: bool = True) -> dict:
    """Write the files to a temporary folder, run the visible tests (tests/), then the hidden test alone.
    PRBED_CACHE=<folder> (optional, for repeated builds while editing specs) keeps results by content hash."""
    cache = os.environ.get("PRBED_CACHE")
    if cache:
        key = hashlib.sha256(json.dumps([files, hidden, visible], sort_keys=True).encode()).hexdigest()
        path = Path(cache) / f"{key}.json"
        if path.exists():
            return json.loads(path.read_text())
        out = _run_tests(files, hidden, visible)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out))
        return out
    return _run_tests(files, hidden, visible)


def _run_tests(files: dict[str, str], hidden: str | None, visible: bool) -> dict:
    out = {}
    with tempfile.TemporaryDirectory(prefix="prbed-") as tmp:
        folder = Path(tmp)
        write_repo(files, folder)
        if visible:
            out["visible"] = run_pytest(folder, "tests")
        if hidden is not None:
            (folder / "tests").mkdir(exist_ok=True)
            (folder / "tests" / HIDDEN_NAME).write_text(hidden)
            out["hidden"] = run_pytest(folder, f"tests/{HIDDEN_NAME}")
    return out
