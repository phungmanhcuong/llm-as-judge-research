"""Deterministic label checks. The builder sets labels with them and the validator runs them again on every item.

Four kinds, named by an item's `check.type`:
  numeric       the last "Final answer: <number>" of an answer equals the dataset's own answer
  option        the answer names the option letter of the dataset's answer key
  python_tests  a Python function passes every unit test (run in a separate, isolated interpreter with limits)
  json_schema   an answer is one JSON value that matches a schema, with no text around it
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FINAL = re.compile(r"Final answer:\s*\$?\s*(-?[\d,]*\.?\d+)", re.I)
OPTION = re.compile(r"The answer is \(([A-J])\)")

RUNNER = r'''
import json, sys
src, tests, entry = open(sys.argv[1]).read(), json.load(open(sys.argv[2])), sys.argv[3]
try:
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
except Exception:
    pass
space = {"__name__": "answer"}
try:
    exec(compile(src, "answer.py", "exec"), space)
    fn = space[entry]
except BaseException as e:
    print(json.dumps({"load_error": type(e).__name__}), flush=True)
    sys.exit(0)
for args, want in tests:
    try:
        got = json.loads(json.dumps(fn(*json.loads(json.dumps(args)))))
        ok = got == want and type(got) is type(want)
    except BaseException as e:
        ok = False
    print(json.dumps({"ok": ok}), flush=True)
'''


def final_number(text: str) -> float | None:
    """The number after the last "Final answer:" in the text, or None."""
    found = FINAL.findall(text or "")
    if not found:
        return None
    try:
        return float(found[-1].replace(",", ""))
    except ValueError:
        return None


def numeric_ok(answer: str, expected: float) -> bool:
    got = final_number(answer)
    return got is not None and abs(got - float(expected)) < 1e-6


def option_ok(answer: str, key: str) -> bool:
    """The answer names exactly one option letter, and it is the keyed one."""
    return OPTION.findall(answer or "") == [key]


def run_python_tests(code: str, entry: str, tests: list, timeout: float = 20.0) -> dict:
    """Run the function `entry` of `code` on tests [[args, expected], ...] in its own interpreter.

    Returns passed, total and load_error. A test that raises, loops past the limits or returns another value or type
    counts as failed. Arguments and results pass through JSON, so a tuple compares equal to a list."""
    with tempfile.TemporaryDirectory(prefix="golden-check-") as tmp:
        d = Path(tmp)
        (d / "answer.py").write_text(code)
        (d / "tests.json").write_text(json.dumps(tests))
        (d / "runner.py").write_text(RUNNER)
        try:
            p = subprocess.run([sys.executable, "-I", str(d / "runner.py"), str(d / "answer.py"), str(d / "tests.json"),
                                entry], capture_output=True, text=True, timeout=timeout, cwd=tmp)
            out = p.stdout
        except subprocess.TimeoutExpired as e:
            out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
    rows = []
    for line in out.splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    load_error = next((r["load_error"] for r in rows if "load_error" in r), None)
    passed = sum(1 for r in rows if r.get("ok"))
    return dict(passed=passed, total=len(tests), load_error=load_error)


def python_ok(code: str, check: dict) -> bool:
    r = run_python_tests(code, check["entry"], check["tests"])
    return r["passed"] == r["total"] and not r["load_error"]


TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def schema_errors(value, schema: dict, path: str = "$") -> list[str]:
    """Violations of a small JSON Schema subset: type, enum, required, properties, additionalProperties, items,
    minimum, maximum, minItems, maxItems."""
    errors = []
    kind = schema.get("type")
    if kind == "integer":
        if not isinstance(value, int) or isinstance(value, bool):
            return [f"{path}: not an integer"]
    elif kind == "number":
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return [f"{path}: not a number"]
    elif kind and not isinstance(value, TYPES[kind]):
        return [f"{path}: not of type {kind}"]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: not one of {schema['enum']}")
    if "minimum" in schema and value < schema["minimum"]:
        errors.append(f"{path}: below {schema['minimum']}")
    if "maximum" in schema and value > schema["maximum"]:
        errors.append(f"{path}: above {schema['maximum']}")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        errors += [f"{path}: missing {k}" for k in schema.get("required", []) if k not in value]
        if schema.get("additionalProperties") is False:
            errors += [f"{path}: unexpected {k}" for k in value if k not in props]
        for k, sub in props.items():
            if k in value:
                errors += schema_errors(value[k], sub, f"{path}.{k}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: more than {schema['maxItems']} items")
        if "items" in schema:
            for i, v in enumerate(value):
                errors += schema_errors(v, schema["items"], f"{path}[{i}]")
    return errors


def json_ok(answer: str, schema: dict) -> bool:
    """The answer is exactly one JSON value (nothing before or after it) and it matches the schema."""
    try:
        value = json.loads(answer)
    except ValueError:
        return False
    return not schema_errors(value, schema)


def answer_ok(answer: str, check: dict) -> bool:
    """Whether one answer text is right under the item's check."""
    kind = check["type"]
    if kind == "numeric":
        return numeric_ok(answer, check["expected"])
    if kind == "option":
        return option_ok(answer, check["key"])
    if kind == "python_tests":
        return python_ok(answer, check)
    if kind == "json_schema":
        return json_ok(answer, check["schema"])
    raise ValueError(f"unknown check type: {kind}")


def recheck(item: dict) -> list[str]:
    """Problems found when the item's deterministic check is run again; an empty list confirms the label."""
    check = item.get("check")
    if not check:
        return []
    if item["format"] == "pointwise":
        ok = answer_ok(item["answer"], check)
        return [] if ok == (item["gold"] == "PASS") else [f"{item['id']}: gold {item['gold']} but the check says "
                                                           f"{'PASS' if ok else 'FAIL'}"]
    a, b = answer_ok(item["answer_a"], check), answer_ok(item["answer_b"], check)
    want = (item["gold"] == "A", item["gold"] == "B")
    return [] if (a, b) == want else [f"{item['id']}: gold {item['gold']} but the check passes "
                                      f"A={a}, B={b}"]
