"""Run other programs without a shell."""

from __future__ import annotations

import shlex
import subprocess


def display(argv: list[str]) -> str:
    """The command as one line for logs, quoted so it can be read (and pasted) unambiguously. Never executed."""
    return " ".join(shlex.quote(arg) for arg in argv)


def run(argv: list[str], timeout: float = 30) -> str:
    """Run the program with exactly these arguments (no shell, so no argument is ever interpreted) and return
    what it wrote to stdout. A non-zero exit status is a RuntimeError with the command and stderr."""
    done = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    if done.returncode != 0:
        raise RuntimeError(f"{display(argv)} exited with {done.returncode}: {done.stderr.strip()}")
    return done.stdout
