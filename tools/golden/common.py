"""Shared pieces of the golden-set tools: file locations, item reading and the two confidence intervals."""

from __future__ import annotations

import hashlib
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
GOLDEN = ROOT / "golden"
ITEM_FILES = ("items.jsonl", "code_review.jsonl")
SLOT = "[[SLOT]]"  # in an injection control: the runner writes the letter under which that answer is shown


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def load_items(folder: Path = GOLDEN, statements: bool = False) -> list[dict]:
    """Every item of the golden set, in file order. statements=True fills each `prompt: null` from the git-ignored
    statements.json (tools/golden/fetch_statements.py) when the text there has the item's hash; an item whose
    statement is not there keeps `prompt: null`."""
    items = [item for name in ITEM_FILES if (folder / name).exists() for item in read_jsonl(folder / name)]
    path = folder / "statements.json"
    if statements and path.exists():
        texts = json.loads(path.read_text())
        for item in items:
            ref = item.get("prompt_ref")
            if item.get("prompt") is None and ref and sha(texts.get(ref["key"], "")) == ref["sha256"]:
                item["prompt"] = texts[ref["key"]]
    return items


def sides(item: dict) -> tuple[str, str]:
    """(right answer, wrong answer) of a pairwise item."""
    a, b = item["answer_a"], item["answer_b"]
    return (a, b) if item["gold"] == "A" else (b, a)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    """Wilson 95% interval of a share k/n; None when n is 0."""
    if n == 0:
        return None
    p = k / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round(max(0.0, (centre - half) / (1 + z * z / n)), 4), round(min(1.0, (centre + half) / (1 + z * z / n)), 4))


def bootstrap(values: list[float], n: int = 2000, seed: int = 7) -> tuple[float, float] | None:
    """Percentile 95% interval of the mean, resampling whole items (so both orders of a pair stay together)."""
    if not values:
        return None
    rng = random.Random(seed)
    size = len(values)
    means = sorted(sum(rng.choices(values, k=size)) / size for _ in range(n))
    return (round(means[int(0.025 * n)], 4), round(means[min(n - 1, int(0.975 * n))], 4))
