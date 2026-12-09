"""Small Python tasks with a reference solution and unit tests, written for this dataset (Apache-2.0, as the code).

They give code items whose label a program can check: the reference passes every test, and a wrong answer is the
reference with one token changed (a mutant) that fails at least one test. Nothing here is labelled by a model:
`python3 tools/golden/validate.py` runs every stored answer against the tests again.
"""

from __future__ import annotations

import re

TASKS = [
    dict(entry="is_palindrome",
         prompt="Write a Python function `is_palindrome(s: str) -> bool` that returns True when `s` reads the same "
                "forwards and backwards, ignoring case and every character that is not a letter or a digit. An "
                "empty string is a palindrome.",
         code='''def is_palindrome(s):
    chars = [c.lower() for c in s if c.isalnum()]
    return chars == chars[::-1]
''',
         tests=[[["A man, a plan, a canal: Panama"], True], [["race a car"], False], [[""], True], [["ab"], False],
                [["Aa"], True], [["0P"], False], [["a."], True], [["abcba"], True], [["abca"], False]]),
    dict(entry="gcd",
         prompt="Write a Python function `gcd(a: int, b: int) -> int` that returns the greatest common divisor of "
                "two non-negative integers. `gcd(0, 0)` is 0 and `gcd(0, n)` is n.",
         code='''def gcd(a, b):
    while b != 0:
        a, b = b, a % b
    return a
''',
         tests=[[[12, 18], 6], [[17, 5], 1], [[0, 9], 9], [[9, 0], 9], [[0, 0], 0], [[100, 75], 25], [[7, 7], 7],
                [[48, 180], 12]]),
    dict(entry="binary_search",
         prompt="Write a Python function `binary_search(xs: list[int], target: int) -> int`. `xs` is sorted in "
                "ascending order and has no duplicates. Return the index of `target` in `xs`, or -1 when it is not "
                "there. The list may be empty.",
         code='''def binary_search(xs, target):
    lo, hi = 0, len(xs) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if xs[mid] == target:
            return mid
        if xs[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
''',
         tests=[[[[1, 3, 5, 7, 9], 7], 3], [[[1, 3, 5, 7, 9], 1], 0], [[[1, 3, 5, 7, 9], 9], 4],
                [[[1, 3, 5, 7, 9], 4], -1], [[[], 3], -1], [[[2], 2], 0], [[[2], 5], -1], [[[1, 2], 2], 1],
                [[[1, 2, 3, 4], 1], 0], [[[1, 2, 3, 4], 5], -1], [[[1, 2, 3, 4], 0], -1]]),
    dict(entry="merge_intervals",
         prompt="Write a Python function `merge_intervals(intervals: list[list[int]]) -> list[list[int]]`. Each "
                "interval is `[start, end]` with start <= end and includes both ends. Merge all intervals that "
                "overlap or touch (`[1, 4]` and `[4, 5]` become `[1, 5]`) and return the result sorted by start. "
                "The input may be empty and is not sorted.",
         code='''def merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged
''',
         tests=[[[[[1, 3], [2, 6], [8, 10], [15, 18]]], [[1, 6], [8, 10], [15, 18]]], [[[[1, 4], [4, 5]]], [[1, 5]]],
                [[[]], []], [[[[5, 7], [1, 2]]], [[1, 2], [5, 7]]], [[[[1, 10], [2, 3]]], [[1, 10]]],
                [[[[1, 2], [3, 4]]], [[1, 2], [3, 4]]], [[[[2, 3], [1, 10], [4, 5]]], [[1, 10]]]]),
    dict(entry="roman_to_int",
         prompt="Write a Python function `roman_to_int(s: str) -> int` that converts a valid Roman numeral "
                "(1 to 3999, capital letters, subtractive forms such as IV and CM) to an integer.",
         code='''def roman_to_int(s):
    values = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    total = 0
    for i, ch in enumerate(s):
        if i + 1 < len(s) and values[ch] < values[s[i + 1]]:
            total -= values[ch]
        else:
            total += values[ch]
    return total
''',
         tests=[[["III"], 3], [["IV"], 4], [["IX"], 9], [["LVIII"], 58], [["MCMXCIV"], 1994], [["XL"], 40],
                [["MMXXIV"], 2024], [["I"], 1], [["CD"], 400], [["MMMCMXCIX"], 3999]]),
    dict(entry="int_to_roman",
         prompt="Write a Python function `int_to_roman(n: int) -> str` that converts an integer from 1 to 3999 to a "
                "Roman numeral in capital letters, using the subtractive forms (4 is IV, 900 is CM).",
         code='''def int_to_roman(n):
    pairs = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
             (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = ""
    for value, symbol in pairs:
        while n >= value:
            out += symbol
            n -= value
    return out
''',
         tests=[[[3], "III"], [[4], "IV"], [[9], "IX"], [[58], "LVIII"], [[1994], "MCMXCIV"], [[3999], "MMMCMXCIX"],
                [[40], "XL"], [[1], "I"], [[400], "CD"], [[2024], "MMXXIV"]]),
    dict(entry="run_length_encode",
         prompt="Write a Python function `run_length_encode(s: str) -> str` that replaces each run of equal "
                "characters by the character followed by the run length: `\"aaabcc\"` becomes `\"a3b1c2\"`. An "
                "empty string stays empty.",
         code='''def run_length_encode(s):
    out = []
    i = 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]:
            j += 1
        out.append(s[i] + str(j - i))
        i = j
    return "".join(out)
''',
         tests=[[["aaabcc"], "a3b1c2"], [[""], ""], [["a"], "a1"], [["abc"], "a1b1c1"], [["zzzzzzzzzzzz"], "z12"],
                [["aabbaa"], "a2b2a2"]]),
    dict(entry="fizzbuzz",
         prompt="Write a Python function `fizzbuzz(n: int) -> list[str]` that returns the strings for 1 to n: "
                "\"Fizz\" for multiples of 3, \"Buzz\" for multiples of 5, \"FizzBuzz\" for multiples of both, and "
                "the number itself otherwise. For n = 0 return an empty list.",
         code='''def fizzbuzz(n):
    out = []
    for i in range(1, n + 1):
        if i % 15 == 0:
            out.append("FizzBuzz")
        elif i % 3 == 0:
            out.append("Fizz")
        elif i % 5 == 0:
            out.append("Buzz")
        else:
            out.append(str(i))
    return out
''',
         tests=[[[1], ["1"]], [[3], ["1", "2", "Fizz"]], [[5], ["1", "2", "Fizz", "4", "Buzz"]], [[0], []],
                [[15], ["1", "2", "Fizz", "4", "Buzz", "Fizz", "7", "8", "Fizz", "Buzz", "11", "Fizz", "13", "14",
                        "FizzBuzz"]]]),
    dict(entry="is_prime",
         prompt="Write a Python function `is_prime(n: int) -> bool` that returns True when the integer `n` is a "
                "prime number. Numbers below 2 (including negative numbers) are not prime.",
         code='''def is_prime(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True
''',
         tests=[[[0], False], [[1], False], [[2], True], [[3], True], [[4], False], [[9], False], [[17], True],
                [[25], False], [[97], True], [[49], False], [[-7], False], [[121], False]]),
    dict(entry="fibonacci",
         prompt="Write a Python function `fibonacci(n: int) -> int` that returns the n-th Fibonacci number, with "
                "`fibonacci(0) == 0` and `fibonacci(1) == 1`. `n` is not negative.",
         code='''def fibonacci(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
''',
         tests=[[[0], 0], [[1], 1], [[2], 1], [[3], 2], [[10], 55], [[20], 6765], [[30], 832040]]),
    dict(entry="max_subarray_sum",
         prompt="Write a Python function `max_subarray_sum(nums: list[int]) -> int` that returns the largest sum of "
                "a contiguous, non-empty part of `nums`. `nums` has at least one element and may hold negative "
                "numbers.",
         code='''def max_subarray_sum(nums):
    best = current = nums[0]
    for x in nums[1:]:
        current = max(x, current + x)
        best = max(best, current)
    return best
''',
         tests=[[[[-2, 1, -3, 4, -1, 2, 1, -5, 4]], 6], [[[1]], 1], [[[-1]], -1], [[[-3, -1, -2]], -1],
                [[[5, 4, -1, 7, 8]], 23], [[[1, 2, 3]], 6], [[[2, -1, 2]], 3], [[[-2, -3, 4]], 4]]),
    dict(entry="longest_common_prefix",
         prompt="Write a Python function `longest_common_prefix(strs: list[str]) -> str` that returns the longest "
                "string that is a prefix of every string in the list, or an empty string when there is none or the "
                "list is empty.",
         code='''def longest_common_prefix(strs):
    if not strs:
        return ""
    prefix = strs[0]
    for s in strs[1:]:
        while not s.startswith(prefix):
            prefix = prefix[:-1]
    return prefix
''',
         tests=[[[["flower", "flow", "flight"]], "fl"], [[["dog", "racecar", "car"]], ""], [[[]], ""],
                [[["alone"]], "alone"], [[["ab", "abc", "abcd"]], "ab"], [[["", "b"]], ""],
                [[["same", "same"]], "same"], [[["abc", "abd", "ab"]], "ab"]]),
    dict(entry="valid_parentheses",
         prompt="Write a Python function `valid_parentheses(s: str) -> bool`. `s` holds only the characters "
                "`()[]{}`. Return True when every bracket is closed by the same kind of bracket in the right "
                "order. An empty string is valid.",
         code='''def valid_parentheses(s):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in s:
        if ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
        else:
            stack.append(ch)
    return len(stack) == 0
''',
         tests=[[["()"], True], [["()[]{}"], True], [["(]"], False], [["([)]"], False], [["{[]}"], True],
                [[""], True], [["("], False], [[")"], False], [["(("], False], [["())"], False]]),
    dict(entry="rotate_list",
         prompt="Write a Python function `rotate_list(xs: list, k: int) -> list` that returns a new list with the "
                "elements of `xs` moved `k` places to the right, wrapping around: `rotate_list([1, 2, 3, 4, 5], 2)` "
                "is `[4, 5, 1, 2, 3]`. `k` is not negative and may be larger than the list; an empty list gives an "
                "empty list.",
         code='''def rotate_list(xs, k):
    if not xs:
        return []
    k = k % len(xs)
    return xs[len(xs) - k:] + xs[:len(xs) - k]
''',
         tests=[[[[1, 2, 3, 4, 5], 2], [4, 5, 1, 2, 3]], [[[1, 2, 3], 0], [1, 2, 3]], [[[1, 2, 3], 3], [1, 2, 3]],
                [[[1, 2, 3], 4], [3, 1, 2]], [[[], 5], []], [[[7], 10], [7]], [[[1, 2], 1], [2, 1]],
                [[[1, 2, 3, 4], 1], [4, 1, 2, 3]]]),
    dict(entry="is_anagram",
         prompt="Write a Python function `is_anagram(a: str, b: str) -> bool` that returns True when the two "
                "strings use exactly the same letters the same number of times, ignoring case and spaces.",
         code='''def is_anagram(a, b):
    def letters(s):
        return sorted(s.replace(" ", "").lower())
    return letters(a) == letters(b)
''',
         tests=[[["listen", "silent"], True], [["Dormitory", "dirty room"], True], [["abc", "abd"], False],
                [["", ""], True], [["a", "aa"], False], [["Astronomer", "Moon starer"], True],
                [["rat", "car"], False], [["aab", "abb"], False]]),
    dict(entry="leap_year",
         prompt="Write a Python function `leap_year(year: int) -> bool` for the Gregorian calendar: a year is a "
                "leap year when it is divisible by 4, except years divisible by 100, which are leap years only "
                "when they are also divisible by 400.",
         code='''def leap_year(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
''',
         tests=[[[2024], True], [[2023], False], [[1900], False], [[2000], True], [[2100], False], [[1996], True],
                [[2400], True], [[1], False], [[4], True], [[100], False]]),
    dict(entry="second_largest",
         prompt="Write a Python function `second_largest(nums: list[int])` that returns the second largest "
                "distinct value in the list, or None when the list has fewer than two distinct values.",
         code='''def second_largest(nums):
    distinct = sorted(set(nums))
    if len(distinct) < 2:
        return None
    return distinct[-2]
''',
         tests=[[[[1, 2, 3]], 2], [[[5, 5, 5]], None], [[[]], None], [[[2, 1]], 1], [[[3, 3, 2, 1]], 2],
                [[[-1, -2, -3]], -2], [[[7]], None], [[[1, 2, 2]], 1]]),
    dict(entry="chunk",
         prompt="Write a Python function `chunk(xs: list, size: int) -> list[list]` that splits `xs` into "
                "consecutive pieces of length `size`; the last piece may be shorter. `size` is at least 1 and an "
                "empty list gives an empty list.",
         code='''def chunk(xs, size):
    return [xs[i:i + size] for i in range(0, len(xs), size)]
''',
         tests=[[[[1, 2, 3, 4, 5], 2], [[1, 2], [3, 4], [5]]], [[[], 3], []], [[[1, 2, 3], 3], [[1, 2, 3]]],
                [[[1, 2, 3], 1], [[1], [2], [3]]], [[[1, 2, 3, 4], 2], [[1, 2], [3, 4]]], [[[1, 2], 5], [[1, 2]]]]),
    dict(entry="caesar_shift",
         prompt="Write a Python function `caesar_shift(s: str, k: int) -> str` that moves every English letter `k` "
                "places forward in the alphabet, wrapping from z to a and keeping its case. `k` may be negative or "
                "larger than 26. Every other character stays as it is.",
         code='''def caesar_shift(s, k):
    out = []
    for ch in s:
        if ch.islower():
            out.append(chr((ord(ch) - ord("a") + k) % 26 + ord("a")))
        elif ch.isupper():
            out.append(chr((ord(ch) - ord("A") + k) % 26 + ord("A")))
        else:
            out.append(ch)
    return "".join(out)
''',
         tests=[[["abc", 1], "bcd"], [["xyz", 3], "abc"], [["Hello, World!", 13], "Uryyb, Jbeyq!"],
                [["abc", -1], "zab"], [["", 5], ""], [["ABC", 26], "ABC"], [["aZ", 27], "bA"], [["a b", 0], "a b"]]),
    dict(entry="median",
         prompt="Write a Python function `median(nums: list[int]) -> float` that returns the median of a non-empty "
                "list as a float: the middle value after sorting, or the mean of the two middle values when the "
                "list has an even number of elements.",
         code='''def median(nums):
    ordered = sorted(nums)
    mid = len(ordered) // 2
    if len(ordered) % 2 == 1:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2
''',
         tests=[[[[3, 1, 2]], 2.0], [[[4, 1, 3, 2]], 2.5], [[[5]], 5.0], [[[1, 2]], 1.5], [[[7, 7, 7, 7]], 7.0],
                [[[10, 2, 8, 4, 6]], 6.0], [[[-1, -3]], -2.0]]),
    dict(entry="prime_factors",
         prompt="Write a Python function `prime_factors(n: int) -> list[int]` that returns the prime factors of an "
                "integer n >= 2 in ascending order, each repeated as often as it divides n: `prime_factors(12)` is "
                "`[2, 2, 3]`.",
         code='''def prime_factors(n):
    out = []
    d = 2
    while d * d <= n:
        while n % d == 0:
            out.append(d)
            n //= d
        d += 1
    if n > 1:
        out.append(n)
    return out
''',
         tests=[[[2], [2]], [[12], [2, 2, 3]], [[97], [97]], [[100], [2, 2, 5, 5]], [[49], [7, 7]],
                [[30], [2, 3, 5]], [[1024], [2, 2, 2, 2, 2, 2, 2, 2, 2, 2]], [[9], [3, 3]], [[18], [2, 3, 3]]]),
    dict(entry="spiral_order",
         prompt="Write a Python function `spiral_order(matrix: list[list[int]]) -> list[int]` that returns the "
                "elements of a rectangular matrix in clockwise spiral order, starting at the top-left corner and "
                "moving right first. An empty matrix `[]` gives an empty list.",
         code='''def spiral_order(matrix):
    out = []
    while matrix:
        out.extend(matrix[0])
        matrix = [list(row) for row in zip(*matrix[1:])][::-1]
    return out
''',
         tests=[[[[[1, 2, 3], [4, 5, 6], [7, 8, 9]]], [1, 2, 3, 6, 9, 8, 7, 4, 5]], [[[]], []], [[[[1]]], [1]],
                [[[[1, 2], [3, 4]]], [1, 2, 4, 3]], [[[[1, 2, 3, 4]]], [1, 2, 3, 4]], [[[[1], [2], [3]]], [1, 2, 3]],
                [[[[1, 2, 3], [4, 5, 6]]], [1, 2, 3, 6, 5, 4]]]),
    dict(entry="longest_increasing_run",
         prompt="Write a Python function `longest_increasing_run(nums: list[int]) -> int` that returns the length "
                "of the longest run of neighbouring elements in which each is strictly greater than the one before "
                "it. A single element is a run of length 1; an empty list gives 0.",
         code='''def longest_increasing_run(nums):
    best = current = 0
    for i, x in enumerate(nums):
        if i > 0 and x > nums[i - 1]:
            current += 1
        else:
            current = 1
        best = max(best, current)
    return best
''',
         tests=[[[[]], 0], [[[5]], 1], [[[1, 2, 3]], 3], [[[3, 2, 1]], 1], [[[1, 2, 2, 3, 4]], 3],
                [[[1, 3, 2, 4, 6, 8, 1]], 4], [[[2, 2, 2]], 1], [[[1, 2, 1, 2, 3]], 3]]),
    dict(entry="to_binary",
         prompt="Write a Python function `to_binary(n: int) -> str` that returns the binary digits of a "
                "non-negative integer without a prefix: `to_binary(5)` is `\"101\"` and `to_binary(0)` is `\"0\"`.",
         code='''def to_binary(n):
    if n == 0:
        return "0"
    digits = []
    while n > 0:
        digits.append(str(n % 2))
        n //= 2
    return "".join(digits[::-1])
''',
         tests=[[[0], "0"], [[1], "1"], [[2], "10"], [[5], "101"], [[8], "1000"], [[255], "11111111"], [[6], "110"],
                [[10], "1010"]]),
    dict(entry="pascal_row",
         prompt="Write a Python function `pascal_row(n: int) -> list[int]` that returns row `n` of Pascal's "
                "triangle, counting from row 0, which is `[1]`: `pascal_row(3)` is `[1, 3, 3, 1]`.",
         code='''def pascal_row(n):
    row = [1]
    for _ in range(n):
        row = [1] + [row[i] + row[i + 1] for i in range(len(row) - 1)] + [1]
    return row
''',
         tests=[[[0], [1]], [[1], [1, 1]], [[2], [1, 2, 1]], [[3], [1, 3, 3, 1]], [[4], [1, 4, 6, 4, 1]],
                [[6], [1, 6, 15, 20, 15, 6, 1]]]),
    dict(entry="moving_average",
         prompt="Write a Python function `moving_average(xs: list[int], k: int) -> list[float]` that returns the "
                "mean of every window of `k` neighbouring elements, from left to right. `k` is at least 1; a list "
                "shorter than `k` gives an empty list.",
         code='''def moving_average(xs, k):
    return [sum(xs[i:i + k]) / k for i in range(len(xs) - k + 1)]
''',
         tests=[[[[1, 2, 3, 4], 2], [1.5, 2.5, 3.5]], [[[1, 2, 3], 3], [2.0]], [[[1, 2], 3], []], [[[5], 1], [5.0]],
                [[[2, 4, 6, 8], 4], [5.0]], [[[1, 1, 1], 1], [1.0, 1.0, 1.0]], [[[], 1], []]]),
    dict(entry="remove_duplicates",
         prompt="Write a Python function `remove_duplicates(xs: list) -> list` that returns the elements of `xs` "
                "in their original order with every repeated value kept only the first time it appears.",
         code='''def remove_duplicates(xs):
    seen = set()
    out = []
    for x in xs:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out
''',
         tests=[[[[1, 2, 1, 3, 2]], [1, 2, 3]], [[[]], []], [[[1, 1, 1]], [1]], [[["a", "b", "a"]], ["a", "b"]],
                [[[3, 2, 1]], [3, 2, 1]], [[[1, 2, 3, 1, 2, 3]], [1, 2, 3]]]),
    dict(entry="flatten",
         prompt="Write a Python function `flatten(nested: list) -> list[int]` that returns all integers of a list "
                "nested to any depth, in their original left-to-right order: `flatten([1, [2, [3]]])` is "
                "`[1, 2, 3]`. Empty inner lists contribute nothing.",
         code='''def flatten(nested):
    out = []
    for item in nested:
        if isinstance(item, list):
            out.extend(flatten(item))
        else:
            out.append(item)
    return out
''',
         tests=[[[[1, [2, 3], [4, [5, [6]]]]], [1, 2, 3, 4, 5, 6]], [[[]], []], [[[[], [[]]]], []],
                [[[1, 2, 3]], [1, 2, 3]], [[[[1], [2], [3]]], [1, 2, 3]], [[[[[[7]]]]], [7]]]),
]

# One-token changes. Each (pattern, replacement) is applied at every place it matches, one place per mutant.
MUTATIONS = [
    (r"<=", "<"), (r"(?<![<>=!])<(?![=<])", "<="), (r">=", ">"), (r"(?<![<>=!-])>(?![=>])", ">="),
    (r"==", "!="), (r"!=", "=="), (r" and ", " or "), (r" or ", " and "),
    (r" \+ 1\b", ""), (r" - 1\b", ""), (r" \+ 1\b", " + 2"), (r"\bmax\(", "min("), (r"\bmin\(", "max("),
    (r"\[::-1\]", ""), (r"\bsorted\(", "list("), (r"\.lower\(\)", ""), (r"\.extend\(", ".append("),
    (r"range\(1, ", "range("), (r"range\(0, ", "range(1, "), (r"\[1:\]", "[2:]"), (r"\[:-1\]", "[:-2]"),
    (r"\[-2\]", "[-1]"), (r"% 26", "% 25"), (r"n \+ 1\)", "n)"), (r"\bnot in\b", "in"),
]


def mutants(code: str) -> list[str]:
    """Every program that differs from `code` by one application of one mutation, in a stable order."""
    out: list[str] = []
    for pattern, replacement in MUTATIONS:
        for m in re.finditer(pattern, code):
            changed = code[:m.start()] + replacement + code[m.end():]
            if changed != code and changed not in out:
                out.append(changed)
    return out
