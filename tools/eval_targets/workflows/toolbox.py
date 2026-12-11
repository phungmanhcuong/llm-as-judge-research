"""Deterministic toolbox for the simulated workflow testbed: 10 real tools over small local fixtures.

Every tool takes JSON arguments and returns JSON. Numbers are rounded to 4 decimals so a replay on any machine
gives the same output. A step input may refer to an earlier step's output with "$<i>" plus an optional path
("$3", "$3.value", "$5[0].total"); resolve() replaces these with the recorded outputs before the tool runs.

    replay(steps, data_dir)  ->  [{"i", "tool", "match"}]   re-executes every step on its (resolved) input
"""

from __future__ import annotations

import ast
import csv
import io
import json
import random
import re
import statistics
from pathlib import Path

SEED = 20261211
ND = 4  # decimals kept in every numeric tool output


def _r(x):
    if isinstance(x, bool) or x is None:
        return x
    if isinstance(x, float):
        y = round(x, ND)
        return int(y) if y == int(y) and abs(y) < 1e15 else y
    return x


# ---------------------------------------------------------------- fixtures

def make_fixtures(seed: int = SEED) -> dict:
    """{"files": {relative path: csv text}, "api": {...}}; a pure function of the seed."""
    rng = random.Random(seed)

    def table(header, rows):
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
        return buf.getvalue()

    files = {}
    regions = ["North", "South", "East", "West"]
    products = ["widget", "gadget", "gizmo", "sprocket"]
    price = {"widget": 12.5, "gadget": 39.9, "gizmo": 7.25, "sprocket": 21.0}
    rows = []
    for k in range(24):
        p = products[(k * 3 + k // 4) % 4]
        status = "returned" if k % 6 == 4 else ("pending" if k % 8 == 7 else "shipped")
        rows.append([f"O{101 + k}", regions[k % 4], p, rng.randint(1, 12),
                     round(price[p] * rng.choice([1.0, 1.0, 0.9, 1.1]), 2), status])
    files["data/orders.csv"] = table(["order_id", "region", "product", "qty", "unit_price_usd", "status"], rows)

    carriers = ["Alpha", "Bravo", "Coast"]
    rows = [[f"S{501 + k}", f"O{101 + (k * 5) % 24}", carriers[k % 3], round(rng.uniform(2, 60), 1),
             rng.randint(20, 900)] for k in range(18)]
    files["data/shipments.csv"] = table(["shipment_id", "order_id", "carrier", "weight_lb", "distance_mi"], rows)

    rows = []
    for k in range(21):
        st = f"ST{1 + k % 3}"
        rows.append([f"R{k + 1:02d}", st, 1 + k // 3, round(rng.uniform(58, 97) + (k % 3) * 2, 1), rng.randint(30, 90)])
    rows[7][4] = ""          # a reading without humidity
    rows[13][3] = 999.0      # a sensor glitch
    files["data/sensors.csv"] = table(["reading_id", "station", "day", "temp_f", "humidity_pct"], rows)

    depts = ["Eng", "Ops", "Sales", "Support"]
    offices = ["Lisbon", "Graz", "Tartu"]
    rows = [[f"E{k + 1:02d}", depts[k % 4], offices[(k + k // 4) % 3], rng.randrange(31000, 98000, 500),
             rng.randint(1, 19)] for k in range(20)]
    files["data/employees.csv"] = table(["emp_id", "dept", "office", "salary_eur", "years"], rows)

    rows = [[f"SKU-{k + 1:02d}", f"W{1 + k % 2}", rng.randint(0, 140), rng.choice([20, 40, 60]),
             round(rng.uniform(1.5, 48), 2)] for k in range(16)]
    files["data/inventory.csv"] = table(["sku", "warehouse", "on_hand", "reorder_level", "unit_cost_usd"], rows)

    teams = ["Atlas", "Borealis", "Cygnus"]
    cats = ["travel", "software", "hardware", "training"]
    rows = [[f"X{k + 1:02d}", teams[k % 3], cats[(k + k // 3) % 4], round(rng.uniform(40, 1800), 2), 1 + k % 2 + (k % 5 == 0)]
            for k in range(24)]
    files["data/expenses.csv"] = table(["expense_id", "team", "category", "amount_gbp", "month"], rows)

    rows = [[f"M{k + 1:02d}", "ABC"[k % 3], 1 + k // 3, round(rng.uniform(800, 5200), 1)] for k in range(18)]
    rows[4][3] = -1250.0     # a meter rollover recorded as a negative reading
    rows[11][3] = ""         # a reading that never arrived
    files["data/energy.csv"] = table(["reading_id", "site", "month", "kwh"], rows)

    runners = ["Ines", "Tomas", "Mirela", "Otto"]
    rows = []
    for k in range(16):
        d = round(rng.uniform(2.5, 13), 1)
        rows.append([f"RUN{k + 1:02d}", runners[k % 4], 1 + k // 8, d, round(d * rng.uniform(7.2, 10.5), 1)])
    files["data/runs.csv"] = table(["run_id", "runner", "week", "distance_mi", "time_min"], rows)

    api = {
        "fx_rates": {"USD_EUR": 0.9214, "EUR_USD": 1.0853, "GBP_USD": 1.2671, "USD_GBP": 0.7892,
                     "EUR_GBP": 0.8565, "GBP_EUR": 1.1675},
        "products": [{"product": "widget", "category": "hardware", "weight_kg": 0.4},
                     {"product": "gadget", "category": "electronics", "weight_kg": 1.3},
                     {"product": "gizmo", "category": "hardware", "weight_kg": 0.15},
                     {"product": "sprocket", "category": "electronics", "weight_kg": 2.2}],
        "carriers": {"Alpha": {"rate_usd_per_kg": 1.85}, "Bravo": {"rate_usd_per_kg": 2.4},
                     "Coast": {"rate_usd_per_kg": 1.2}},
        "stations": [{"station": "ST1", "city": "Evora", "elevation_m": 240},
                     {"station": "ST2", "city": "Braga", "elevation_m": 190},
                     {"station": "ST3", "city": "Faro", "elevation_m": 12}],
        "tariffs": {"A": {"price_eur_per_kwh": 0.214}, "B": {"price_eur_per_kwh": 0.187},
                    "C": {"price_eur_per_kwh": 0.239}},
        "departments": [{"dept": "Eng", "budget_eur": 380000}, {"dept": "Ops", "budget_eur": 290000},
                        {"dept": "Sales", "budget_eur": 310000}, {"dept": "Support", "budget_eur": 265000}],
        "thresholds": {"heat_alert_c": 30, "monthly_kwh_target": 3000, "long_run_km": 12},
        "warehouses": [{"warehouse": "W1", "city": "Porto", "capacity": 900},
                       {"warehouse": "W2", "city": "Vigo", "capacity": 650}],
    }
    return {"files": files, "api": api}


def write_fixtures(data_dir: Path, fx: dict | None = None) -> None:
    fx = fx or make_fixtures()
    for rel, text in fx["files"].items():
        p = data_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    (data_dir / "api.json").write_text(json.dumps(fx["api"], indent=1, sort_keys=True) + "\n")


# ---------------------------------------------------------------- tools

class ToolError(Exception):
    pass


def _num(s):
    if s == "":
        return None
    try:
        return int(s)
    except ValueError:
        try:
            return float(s)
        except ValueError:
            return s


def t_read_csv(env, path):
    """Rows of a CSV file as a list of objects; numbers are parsed, empty cells become null."""
    p = (env / path).resolve()
    if env.resolve() not in p.parents or not p.is_file():
        raise ToolError(f"no such file: {path}")
    with open(p, newline="") as f:
        return [{k: _num(v) for k, v in row.items()} for row in csv.DictReader(f)]


def t_fetch_api(env, endpoint, key=None):
    """A record of the local API fixture: the whole endpoint, or one entry of it when `key` is given."""
    api = json.loads((env / "api.json").read_text())
    if endpoint not in api:
        raise ToolError(f"unknown endpoint: {endpoint}")
    val = api[endpoint]
    if key is None:
        return val
    if not isinstance(val, dict) or key not in val:
        raise ToolError(f"no entry {key!r} in {endpoint}")
    v = val[key]
    return dict(v, key=key) if isinstance(v, dict) else {"key": key, "value": v}


_OPS = {
    "==": lambda a, b: a == b, "!=": lambda a, b: a != b,
    ">": lambda a, b: a is not None and a > b, ">=": lambda a, b: a is not None and a >= b,
    "<": lambda a, b: a is not None and a < b, "<=": lambda a, b: a is not None and a <= b,
    "in": lambda a, b: a in b, "not_in": lambda a, b: a not in b,
}


def t_filter_rows(env, rows, column, op, value):
    """The rows whose `column` satisfies `op` (==, !=, >, >=, <, <=, in, not_in) against `value`, in order."""
    if op not in _OPS:
        raise ToolError(f"unknown op: {op}")
    return [r for r in rows if _OPS[op](r.get(column), value)]


def t_sort_rows(env, rows, by, descending=False, limit=None):
    """Rows sorted by a column (stable), optionally only the first `limit`."""
    out = sorted(rows, key=lambda r: r[by], reverse=bool(descending))
    return out[:limit] if limit else out


def _agg(vals, fn):
    vals = [v for v in vals if v is not None]
    if fn == "count":
        return len(vals)
    if not vals:
        return None
    if fn == "sum":
        return _r(float(sum(vals)))
    if fn == "mean":
        return _r(sum(vals) / len(vals))
    if fn == "min":
        return _r(float(min(vals)))
    if fn == "max":
        return _r(float(max(vals)))
    if fn == "median":
        return _r(float(statistics.median(vals)))
    raise ToolError(f"unknown fn: {fn}")


def t_aggregate(env, rows, column, fn, group_by=None):
    """fn (sum, mean, min, max, median, count) of a column; null cells are ignored. Without group_by:
    {"value", "rows"}; with group_by: one {group_by, "value", "rows"} per group, in first-seen order."""
    if group_by is None:
        return {"value": _agg([r.get(column) for r in rows], fn), "rows": len(rows)}
    groups = {}
    for r in rows:
        groups.setdefault(r[group_by], []).append(r)
    return [{group_by: g, "value": _agg([r.get(column) for r in rs], fn), "rows": len(rs)} for g, rs in groups.items()]


def t_join_rows(env, left, right, on):
    """Inner join: every left row with the first right row that has the same `on` value; left order kept."""
    index = {}
    for r in right:
        index.setdefault(r[on], r)
    return [dict(index[l[on]], **l) for l in left if l[on] in index]


_UNITS = {  # to the base unit of each dimension
    "kg": ("mass", 1.0), "lb": ("mass", 0.45359237), "g": ("mass", 0.001),
    "km": ("length", 1.0), "mi": ("length", 1.609344), "m": ("length", 0.001),
    "kwh": ("energy", 1.0), "mj": ("energy", 1 / 3.6),
    "h": ("time", 1.0), "min": ("time", 1 / 60),
    "kmh": ("speed", 1.0), "mph": ("speed", 1.609344),
}


def t_convert_units(env, value, from_unit, to_unit):
    """Convert a number between units: kg/lb/g, km/mi/m, kwh/mj, h/min, kmh/mph, c/f."""
    if {from_unit, to_unit} == {"c", "f"}:
        out = (value - 32) * 5 / 9 if from_unit == "f" else value * 9 / 5 + 32
    elif from_unit in _UNITS and to_unit in _UNITS and _UNITS[from_unit][0] == _UNITS[to_unit][0]:
        out = value * _UNITS[from_unit][1] / _UNITS[to_unit][1]
    else:
        raise ToolError(f"cannot convert {from_unit} to {to_unit}")
    return {"value": _r(float(out)), "unit": to_unit}


_BIN = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b}
_FUNCS = {"round": round, "min": min, "max": max, "abs": abs}


def _eval(node, names):
    if isinstance(node, ast.Expression):
        return _eval(node.body, names)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.Name):
        if node.id not in names or names[node.id] is None:
            raise ToolError(f"no value for {node.id}")
        return names[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
        return _BIN[type(node.op)](_eval(node.left, names), _eval(node.right, names))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_eval(node.operand, names)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS and not node.keywords:
        return _FUNCS[node.func.id](*[_eval(a, names) for a in node.args])
    raise ToolError("unsupported expression")


def t_compute(env, expr, vars=None, rows=None, into=None):
    """Arithmetic (+ - * / parentheses, round, min, max, abs) over named values. With `vars`: {"value"}.
    With `rows` and `into`: the rows with a new column `into`, the expression evaluated on each row's columns."""
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError:
        raise ToolError("bad expression")
    try:
        if rows is not None:
            return [dict(r, **{into: _r(float(_eval(tree, dict(vars or {}, **r))))}) for r in rows]
        return {"value": _r(float(_eval(tree, vars or {})))}
    except ZeroDivisionError:
        raise ToolError("division by zero")


def t_validate_rows(env, rows, key, required=None, ranges=None):
    """Data check: duplicate `key` values, null cells in `required` columns, values outside `ranges`
    ({column: [low, high]}). Returns {"checked", "ok", "problems": [{"key", "issue"}]}."""
    problems, seen = [], set()
    for r in rows:
        k = r.get(key)
        if k in seen:
            problems.append({"key": k, "issue": f"duplicate {key}"})
        seen.add(k)
        for c in required or []:
            if r.get(c) is None:
                problems.append({"key": k, "issue": f"missing {c}"})
        for c, (lo, hi) in sorted((ranges or {}).items()):
            v = r.get(c)
            if v is not None and not lo <= v <= hi:
                problems.append({"key": k, "issue": f"{c} out of range [{lo}, {hi}]: {v}"})
    return {"checked": len(rows), "ok": not problems, "problems": problems}


def t_write_report(env, title, fields):
    """Render a short report (title + one line per field, fields in name order) and return {"path", "text"}; nothing is written to disk."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    lines = [f"# {title}", ""] + [f"- {k}: {json.dumps(v, sort_keys=True) if isinstance(v, (list, dict)) else v}" for k, v in sorted(fields.items())]
    return {"path": f"reports/{slug}.md", "text": "\n".join(lines) + "\n"}


TOOLS = {
    "read_csv": t_read_csv, "fetch_api": t_fetch_api, "filter_rows": t_filter_rows, "sort_rows": t_sort_rows,
    "aggregate": t_aggregate, "join_rows": t_join_rows, "convert_units": t_convert_units, "compute": t_compute,
    "validate_rows": t_validate_rows, "write_report": t_write_report,
}


def norm(x):
    """JSON round trip, so recorded and replayed outputs compare by value."""
    return json.loads(json.dumps(x))


def run_tool(data_dir: Path, tool: str, args: dict):
    """The tool's output, or {"error": message} when it refuses the input."""
    try:
        return norm(TOOLS[tool](Path(data_dir), **args))
    except ToolError as e:
        return {"error": str(e)}


# ---------------------------------------------------------------- references and replay

_REF = re.compile(r"^\$(\d+)((?:\.[A-Za-z_][A-Za-z_0-9]*|\[\d+\])*)$")
_TOK = re.compile(r"\.([A-Za-z_][A-Za-z_0-9]*)|\[(\d+)\]")


def resolve(x, outputs: dict):
    """Replace every "$i.path" string in a step input by the recorded output of step i (at that path)."""
    if isinstance(x, str):
        m = _REF.match(x)
        if not m:
            return x
        val = outputs[int(m.group(1))]
        for key, idx in _TOK.findall(m.group(2)):
            val = val[key] if key else val[int(idx)]
        return val
    if isinstance(x, list):
        return [resolve(v, outputs) for v in x]
    if isinstance(x, dict):
        return {k: resolve(v, outputs) for k, v in x.items()}
    return x


def refs(x) -> set:
    """Step numbers a step input refers to."""
    if isinstance(x, str):
        m = _REF.match(x)
        return {int(m.group(1))} if m else set()
    if isinstance(x, list):
        return set().union(*[refs(v) for v in x]) if x else set()
    if isinstance(x, dict):
        return set().union(*[refs(v) for v in x.values()]) if x else set()
    return set()


def replay(steps: list, data_dir: Path) -> list:
    """Re-execute every step's tool on its input (references resolved against the RECORDED outputs of earlier
    steps) and compare with the recorded output. One entry per step: {"i", "tool", "match"}."""
    outputs, res = {}, []
    for s in steps:
        try:
            got = run_tool(data_dir, s["tool"], resolve(s["input"], outputs))
        except (KeyError, IndexError, TypeError) as e:
            got = {"error": f"unresolvable input: {e}"}
        res.append({"i": s["i"], "tool": s["tool"], "match": got == norm(s["output"])})
        outputs[s["i"]] = s["output"]
    return res
