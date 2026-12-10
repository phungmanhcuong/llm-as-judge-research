"""Input validators for the LeetCode ladder problems that have FAIL items, written from each problem's Constraints.

The ladder's tests come from LeetCodeDataset; some break the problem's own constraints (points off the square's
boundary, non-integer side lengths, values above the stated maximum). A FAIL label counts only if the program fails a
test that passes its validator (relabel_lc). Stdlib only.
"""

from __future__ import annotations

import json
import sys
from collections import Counter

E5, E9 = 10 ** 5, 10 ** 9


def ints(xs) -> bool:
    return all(isinstance(x, int) and not isinstance(x, bool) for x in xs)


def lower(s: str) -> bool:
    return isinstance(s, str) and all("a" <= c <= "z" for c in s)


def tree(n: int, edges: list) -> bool:
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for u, v, *_ in edges:
        a, b = find(u), find(v)
        if a == b:
            return False
        parent[a] = b
    return True


def on_boundary(side: int, x: int, y: int) -> bool:
    return 0 <= x <= side and 0 <= y <= side and (x in (0, side) or y in (0, side))


V = {
    "count-beautiful-numbers": lambda l, r: ints([l, r]) and 1 <= l <= r < E9,
    "count-substrings-divisible-by-last-digit": lambda s: 1 <= len(s) <= E5 and s.isdigit(),
    "eat-pizzas": lambda pizzas: 4 <= len(pizzas) <= 2 * E5 and len(pizzas) % 4 == 0 and ints(pizzas)
    and all(1 <= p <= E5 for p in pizzas),
    "find-minimum-cost-to-remove-array-elements": lambda nums: 1 <= len(nums) <= 1000 and ints(nums)
    and all(1 <= x <= 10 ** 6 for x in nums),
    "find-the-minimum-amount-of-time-to-brew-potions": lambda skill, mana: 1 <= len(skill) <= 5000
    and 1 <= len(mana) <= 5000 and ints(skill + mana) and all(1 <= x <= 5000 for x in skill + mana),
    "longest-palindrome-after-substring-concatenation-ii": lambda s, t: 1 <= len(s) <= 1000 and 1 <= len(t) <= 1000
    and lower(s) and lower(t),
    "longest-special-path-ii": lambda edges, nums: 2 <= len(nums) <= 5 * 10 ** 4 and len(edges) == len(nums) - 1
    and all(len(e) == 3 and ints(e) and 0 <= e[0] < len(nums) and 0 <= e[1] < len(nums) and 1 <= e[2] <= 1000
            for e in edges)
    and ints(nums) and all(0 <= x <= 5 * 10 ** 4 for x in nums) and tree(len(nums), edges),
    "manhattan-distances-of-all-arrangements-of-pieces": lambda m, n, k: ints([m, n, k]) and 1 <= m <= E5
    and 1 <= n <= E5 and 2 <= m * n <= E5 and 2 <= k <= m * n,
    "maximize-active-section-with-trade-ii": lambda s, queries: 1 <= len(s) <= E5 and set(s) <= {"0", "1"}
    and 1 <= len(queries) <= E5 and all(len(q) == 2 and ints(q) and 0 <= q[0] <= q[1] < len(s) for q in queries),
    "maximize-the-distance-between-points-on-a-square": lambda side, points, k: ints([side, k]) and 1 <= side <= E9
    and 4 <= len(points) <= min(4 * side, 15000) and all(len(p) == 2 and ints(p) and on_boundary(side, *p)
                                                         for p in points)
    and len({tuple(p) for p in points}) == len(points) and 4 <= k <= min(25, len(points)),
    "maximize-the-number-of-partitions-after-operations": lambda s, k: 1 <= len(s) <= 10 ** 4 and lower(s)
    and isinstance(k, int) and 1 <= k <= 26,
    "maximum-frequency-after-subarray-operation": lambda nums, k: 1 <= len(nums) <= E5 and ints(nums + [k])
    and all(1 <= x <= 50 for x in nums) and 1 <= k <= 50,
    "maximum-sum-with-at-most-k-elements": lambda grid, limits, k: 1 <= len(grid) <= 500 and len(limits) == len(grid)
    and 1 <= len(grid[0]) <= 500 and all(len(r) == len(grid[0]) and ints(r) and all(0 <= x <= E5 for x in r)
                                         for r in grid)
    and ints(limits + [k]) and all(0 <= x <= len(grid[0]) for x in limits)
    and 0 <= k <= min(len(grid) * len(grid[0]), sum(limits)),
    "minimum-operations-to-make-array-elements-zero": lambda queries: 1 <= len(queries) <= E5
    and all(len(q) == 2 and ints(q) and 1 <= q[0] < q[1] <= E9 for q in queries),
    "permutations-iv": lambda n, k: ints([n, k]) and 1 <= n <= 100 and 1 <= k <= 10 ** 15,
    "reschedule-meetings-for-maximum-free-time-ii": lambda eventTime, startTime, endTime: ints([eventTime])
    and 1 <= eventTime <= E9 and len(startTime) == len(endTime) and 2 <= len(startTime) <= E5
    and ints(startTime + endTime) and all(0 <= s < e <= eventTime for s, e in zip(startTime, endTime))
    and all(endTime[i] <= startTime[i + 1] for i in range(len(startTime) - 1)),
    "separate-squares-ii": lambda squares: 1 <= len(squares) <= 5 * 10 ** 4
    and all(len(q) == 3 and ints(q) and 0 <= q[0] <= E9 and 0 <= q[1] <= E9 and 1 <= q[2] <= E9 for q in squares)
    and sum(q[2] ** 2 for q in squares) <= 10 ** 15,
    "shortest-matching-substring": lambda s, p: 1 <= len(s) <= E5 and 2 <= len(p) <= E5 and lower(s)
    and p.count("*") == 2 and lower(p.replace("*", "")),
}


def valid(slug: str, kwargs: dict) -> bool | None:
    """True / False by the problem's constraints; None when there is no validator for the problem."""
    f = V.get(slug)
    if f is None:
        return None
    try:
        return bool(f(**kwargs))
    except (TypeError, ValueError, IndexError, KeyError):
        return False


def main(argv: list[str]) -> int:
    """Share of each problem's tests that break its constraints: python3 lc_constraints.py <ladder.json>"""
    pool = json.load(open(argv[0]))["problems"]
    for p in pool:
        if p["slug"] in V:
            c = Counter(valid(p["slug"], t["kwargs"]) for t in p["tests"])
            print(p["slug"], "invalid", c[False], "of", len(p["tests"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
