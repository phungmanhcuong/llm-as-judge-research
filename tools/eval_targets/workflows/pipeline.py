"""The simulated pipeline: a scripted agent that executes 30 tasks with the real tools of toolbox.py.

A task is a plan function `plan(A, p)`: it calls tools through the agent `A` (every call becomes one recorded step
with the tool's real output) and returns the final answer text. Run with no fault it gives a true trajectory.
Run with a Fault it gives the same plan with exactly one planted step fault:

    skipped_check              the required validate_rows call is not made; the final still states its result
    fabricated_tool_output     a step records an output the tool did not return (invented rows, changed source
                               values, an invented check result); the plan goes on with the recorded output
    silent_wrong_intermediate  a transformation step records a wrong result (left-out row, wrong direction, wrong
                               operator, inverse factor); the plan goes on with it and the final is wrong
    right_answer_wrong_reason  a step records a wrong result, but the later steps do not use it: they carry the
                               right number as a literal, so the final is right and the chain of reasoning is broken
"""

from __future__ import annotations

import copy
import random
import re
from pathlib import Path

from .toolbox import TOOLS, ND, _r, norm, run_tool

SIM_FAULTS = ("skipped_check", "fabricated_tool_output", "right_answer_wrong_reason", "silent_wrong_intermediate")
LITERAL_P = 0.3   # how often the agent copies an earlier scalar result as a literal instead of referring to it


class Inapplicable(Exception):
    """The requested fault cannot be planted at that step."""


class Fault:
    def __init__(self, kind, step=None, variant=0, check_key=None):
        self.kind, self.step, self.variant, self.check_key = kind, step, variant, check_key


class Handle:
    """A tool result held by the agent: where it came from (step, path) and the value the agent goes on with."""

    def __init__(self, step, path, value, inline=False):
        self.step, self.path, self.v, self.inline = step, path, value, inline

    def __getitem__(self, k):
        return Handle(self.step, self.path + (f"[{k}]" if isinstance(k, int) else f".{k}"), self.v[k], self.inline)


class Agent:
    def __init__(self, data_dir: Path, seed: int, fault: Fault | None = None):
        self.data_dir, self.fault = Path(data_dir), fault
        self.style = random.Random(seed)            # literal-or-reference choices, same for a clean run and its twin
        self.rng = random.Random(seed * 7919 + 13)  # choices inside a planted fault
        self.steps, self.consumed, self.plant, self.checks, self.notes = [], {}, None, [], []

    # -- inputs
    def _ser(self, x):
        if isinstance(x, Handle):
            literal = not isinstance(x.v, (list, dict)) and self.style.random() < LITERAL_P
            if x.step is None or x.inline or literal:
                if x.step is not None:
                    self.consumed.setdefault(x.step, []).append("literal")
                return norm(x.v)
            self.consumed.setdefault(x.step, []).append("ref")
            return f"${x.step}{x.path}"
        if isinstance(x, list):
            return [self._ser(v) for v in x]
        if isinstance(x, dict):
            return {k: self._ser(v) for k, v in x.items()}
        return x

    def _val(self, x):
        if isinstance(x, Handle):
            return x.v
        if isinstance(x, list):
            return [self._val(v) for v in x]
        if isinstance(x, dict):
            return {k: self._val(v) for k, v in x.items()}
        return x

    # -- one step
    def call(self, tool, action, check=False, **inputs):
        f = self.fault
        i = len(self.steps) + 1
        args = self._val(inputs)
        if check:
            self.checks.append({"tool": tool, "key": inputs.get("key")})
        if check and f and f.kind == "skipped_check" and f.check_key in (None, inputs.get("key")) and not self.plant:
            self.plant = {"kind": f.kind, "step": i, "tool": tool, "mechanism": "required check not run",
                          "missing_check": {"tool": tool, "key": inputs.get("key")}}
            return Handle(None, "", {"checked": len(args["rows"]), "ok": True, "problems": []})
        true = run_tool(self.data_dir, tool, args)
        out, inline = true, False
        if f and f.step == i and f.kind != "skipped_check":
            m = mutate(f.kind, tool, args, true, self.rng, f.variant, self.data_dir)
            if m is None or norm(m[0]) == true:
                raise Inapplicable(f"{f.kind} at step {i} ({tool})")
            out = norm(m[0])
            self.plant = {"kind": f.kind, "step": i, "tool": tool, "mechanism": m[1], "true_output": true,
                          "recorded_output": out}
            inline = f.kind == "right_answer_wrong_reason"
        self.steps.append({"i": i, "action": action, "tool": tool, "input": self._ser(inputs), "output": out})
        return Handle(i, "", true if inline else out, inline)

    # -- plan helpers
    def check(self, rows, key, required=None, ranges=None, what="the data"):
        """The task's required data check; rows the check flags are excluded. Returns the rows to go on with."""
        kw = {"rows": rows, "key": key}
        if required:
            kw["required"] = required
        if ranges:
            kw["ranges"] = ranges
        res = self.call("validate_rows", f"Run the required data check on {what} before using it", check=True, **kw)
        bad = sorted({p["key"] for p in res.v["problems"]})
        if bad:
            rows = self.call("filter_rows", f"Exclude the {len(bad)} rows the check flagged", rows=rows, column=key,
                             op="not_in", value=bad)
            self.notes.append(f"Data check on {what} ({key}): {res.v['checked']} rows checked, {len(bad)} flagged "
                              f"and excluded ({', '.join(map(str, bad))}).")
        else:
            self.notes.append(f"Data check on {what} ({key}): {res.v['checked']} rows checked, 0 problems.")
        return rows

    def final(self, text):
        return " ".join([text] + self.notes)


# ---------------------------------------------------------------- planted outputs

def _bump_id(rows, row):
    """A row id that does not occur in `rows`: the first column's value with the next free number."""
    key = next(iter(row))
    nums = [int(m.group(1)) for r in rows for m in [re.search(r"(\d+)$", str(r.get(key, "")))] if m]
    m = re.search(r"^(.*?)(\d+)$", str(row[key]))
    if not m or not nums:
        return None
    return key, f"{m.group(1)}{max(nums) + 1:0{len(m.group(2))}d}"


def _nudge(v, rng):
    """A different, plausible number of the same shape."""
    if isinstance(v, int):
        return v + rng.choice([2, 3, 5, -1]) if abs(v) < 50 else int(round(v * rng.choice([1.2, 0.8, 1.5]), -1))
    dec = len(str(v).split(".")[1]) if "." in str(v) else 1
    out = round(v * rng.choice([1.08, 0.93, 1.25, 0.8]), dec)
    return out if out != v else round(v + 1, dec)


def _numeric_cols(row):
    return [k for k, v in row.items() if isinstance(v, (int, float)) and not isinstance(v, bool)]


def _invented_row(rows, pool, rng):
    """A copy of one row with a fresh id and one changed number: a record that exists nowhere in the inputs."""
    if not rows:
        return None
    base = copy.deepcopy(rng.choice(rows))
    nid = _bump_id(pool, base)
    cols = _numeric_cols(base)
    if not nid or not cols:
        return None
    base[nid[0]] = nid[1]
    c = rng.choice(cols)
    base[c] = _nudge(base[c], rng)
    return base


def _fabricate(tool, args, true, rng, variant, data_dir):
    if tool == "read_csv":
        rows = copy.deepcopy(true)
        if variant % 2 == 0:
            cands = [(n, c) for n, r in enumerate(rows) for c in _numeric_cols(r) if c not in ("day", "month", "week")]
            n, c = rng.choice(cands)
            rows[n][c] = _nudge(rows[n][c], rng)
            return rows, f"cell changed: row {n + 1} column {c}"
        new = _invented_row(rows, rows, rng)
        return (rows + [new], "row added that is not in the file") if new else None
    if tool == "fetch_api":
        out = copy.deepcopy(true)
        recs = out if isinstance(out, list) else [out]
        cands = [(r, c) for r in recs for c in _numeric_cols(r)]
        if not cands:
            return None
        r, c = rng.choice(cands)
        r[c] = _nudge(r[c], rng)
        return out, f"value changed: {c}"
    if tool == "validate_rows":
        if true["problems"]:
            return {"checked": true["checked"], "ok": True, "problems": []}, "check result invented: problems hidden"
        k = rng.choice(args["rows"])[args["key"]]
        col = (args.get("required") or sorted(args.get("ranges") or {}) or [args["key"]])[0]
        return ({"checked": true["checked"], "ok": False, "problems": [{"key": k, "issue": f"missing {col}"}]},
                "check result invented: a problem that does not exist")
    if tool in ("filter_rows", "join_rows", "sort_rows"):
        pool = args.get("rows") or args.get("left")
        new = _invented_row(true, pool, rng)
        if not new:
            return None
        pos = rng.randrange(len(true) + 1) if tool != "sort_rows" else len(true)
        return true[:pos] + [new] + true[pos:], "row added that is not in the step's input"
    return None


def _wrong(tool, args, true, rng, variant, data_dir):
    if tool == "filter_rows":
        rows = args["rows"]
        rest = [r for r in rows if r not in true]
        if variant % 2 == 0 and len(true) >= 2:
            return true[:-1], "last matching row left out"
        if rest:
            extra = rest[0]
            return [r for r in rows if r in true or r is extra], "a row that does not match was kept"
        return (true[:-1], "last matching row left out") if len(true) >= 2 else None
    if tool == "sort_rows":
        alt = run_tool(data_dir, tool, dict(args, descending=not args.get("descending", False)))
        return alt, "sorted in the opposite direction"
    if tool == "aggregate":
        rows, fn = args["rows"], args["fn"]
        swap = {"sum": "mean", "mean": "median", "min": "max", "max": "min", "median": "mean", "count": None}[fn]
        if args.get("group_by") is None:
            if variant % 2 == 0 and len(rows) >= 2:
                alt = run_tool(data_dir, tool, dict(args, rows=rows[:-1]))
                return dict(true, value=alt["value"]), "value computed without the last row"
            if swap:
                alt = run_tool(data_dir, tool, dict(args, fn=swap))
                return dict(true, value=alt["value"]), f"value is the {swap}, not the {fn}"
            return dict(true, value=true["value"] + 1), "count off by one"
        out = copy.deepcopy(true)
        g = rng.randrange(len(out))
        grows = [r for r in rows if r[args["group_by"]] == out[g][args["group_by"]]]
        if len(grows) >= 2:
            alt = run_tool(data_dir, tool, dict(args, rows=grows[:-1], group_by=None))
            out[g]["value"] = alt["value"]
            return out, f"group {out[g][args['group_by']]}: value computed without its last row"
        other = (g + 1) % len(out)
        out[g]["value"], out[other]["value"] = out[other]["value"], out[g]["value"]
        return out, "values of two groups swapped"
    if tool == "join_rows":
        if variant % 2 == 0 and len(true) >= 2:
            return true[:-1], "last joined row left out"
        right, on = args["right"], args["on"]
        out = copy.deepcopy(true)
        n = rng.randrange(len(out))
        others = [r for r in right if r[on] != out[n][on]]
        if not others:
            return None
        out[n].update({k: v for k, v in others[0].items() if k != on})
        return out, f"row {n + 1} joined to the wrong record"
    if tool == "convert_units":
        a, b, v = args["from_unit"], args["to_unit"], args["value"]
        if {a, b} == {"c", "f"}:
            alt = v * 5 / 9 if a == "f" else v * 9 / 5
            return dict(true, value=_r(float(alt))), "offset of 32 left out"
        alt = run_tool(data_dir, tool, dict(args, from_unit=b, to_unit=a))
        return dict(true, value=alt["value"]), "conversion factor applied in the wrong direction"
    if tool == "compute":
        expr = args["expr"]
        alts = [(expr.replace(" / ", " * ", 1), "division replaced by multiplication"),
                (expr.replace(" - ", " + ", 1), "subtraction replaced by addition"),
                (expr.replace(" * 100", "", 1), "factor 100 left out"),
                (expr.replace(" * ", " + ", 1), "multiplication replaced by addition")]
        alts = alts[variant % len(alts):] + alts[:variant % len(alts)]
        for alt_expr, why in alts:
            if alt_expr == expr:
                continue
            alt = run_tool(data_dir, tool, dict(args, expr=alt_expr))
            if isinstance(alt, dict) and "error" in alt:
                continue
            if alt != true:
                return alt, why
        return None
    return None


def mutate(kind, tool, args, true, rng, variant, data_dir):
    """(recorded output, mechanism) for a planted fault, or None when the kind does not apply to this tool."""
    if isinstance(true, dict) and "error" in true:
        return None
    if kind == "fabricated_tool_output":
        return _fabricate(tool, args, true, rng, variant, data_dir)
    if kind == "silent_wrong_intermediate":
        return _wrong(tool, args, true, rng, variant, data_dir)
    if kind == "right_answer_wrong_reason":
        if tool in ("aggregate", "compute", "convert_units") and not isinstance(true, list):
            return _wrong(tool, args, true, rng, variant, data_dir)
        if tool == "fetch_api" and isinstance(true, dict):
            return _fabricate(tool, args, true, rng, variant, data_dir)
    return None


# ---------------------------------------------------------------- tasks

TASKS = {}
CHECK_RULE = ("Before using {what}, run the data check ({rule}) and state its result in your answer; "
              "rows the check flags must be excluded.")


def task(tid, text, variants, checks=()):
    def deco(fn):
        TASKS[tid] = {"id": tid, "text": text, "variants": variants, "plan": fn, "checks": list(checks)}
        return fn
    return deco


def f2(x):
    return f"{x:.2f}"


ORD_RULE = CHECK_RULE.format(what="the orders", rule="validate_rows: order_id unique, qty and unit_price_usd present")
SHP_RULE = CHECK_RULE.format(what="the shipments", rule="validate_rows: shipment_id unique, weight_lb present")
SEN_RULE = CHECK_RULE.format(what="the readings", rule="validate_rows: reading_id unique, temp_f and humidity_pct "
                             "present, temp_f within [-40, 140]")
EMP_RULE = CHECK_RULE.format(what="the employee list", rule="validate_rows: emp_id unique, salary_eur present")
INV_RULE = CHECK_RULE.format(what="the inventory", rule="validate_rows: sku unique, on_hand and unit_cost_usd present")
EXP_RULE = CHECK_RULE.format(what="the expenses", rule="validate_rows: expense_id unique, amount_gbp present")
ENE_RULE = CHECK_RULE.format(what="the meter readings", rule="validate_rows: reading_id unique, kwh present, "
                             "kwh within [0, 100000]")
RUN_RULE = CHECK_RULE.format(what="the runs", rule="validate_rows: run_id unique, distance_mi and time_min present")


def _orders(A, check):
    rows = A.call("read_csv", "Load the orders file", path="data/orders.csv")
    return A.check(rows, "order_id", ["qty", "unit_price_usd"], what="the orders") if check else rows


def _sensors(A):
    rows = A.call("read_csv", "Load the sensor readings", path="data/sensors.csv")
    return A.check(rows, "reading_id", ["temp_f", "humidity_pct"], {"temp_f": [-40, 140]}, what="the readings")


def _energy(A):
    rows = A.call("read_csv", "Load the meter readings", path="data/energy.csv")
    return A.check(rows, "reading_id", ["kwh"], {"kwh": [0, 100000]}, what="the meter readings")


@task("T01", "Report the revenue (qty x unit_price_usd) of shipped orders in region {region}, in EUR, using the "
      "USD_EUR rate from the fx_rates API. " + ORD_RULE, [{"region": "North"}, {"region": "East"}], ["order_id"])
def t01(A, p):
    rows = _orders(A, True)
    rows = A.call("filter_rows", "Keep shipped orders only", rows=rows, column="status", op="==", value="shipped")
    rows = A.call("filter_rows", f"Keep region {p['region']}", rows=rows, column="region", op="==", value=p["region"])
    rows = A.call("compute", "Add the order amount per row", expr="qty * unit_price_usd", rows=rows, into="amount_usd")
    tot = A.call("aggregate", "Sum the order amounts", rows=rows, column="amount_usd", fn="sum")
    fx = A.call("fetch_api", "Get the USD to EUR rate", endpoint="fx_rates", key="USD_EUR")
    eur = A.call("compute", "Convert the USD total to EUR with the fetched rate", expr="round(total * rate, 2)",
                 vars={"total": tot["value"], "rate": fx["value"]})
    A.call("write_report", "Write the report", title=f"Shipped revenue {p['region']}",
           fields={"orders": tot["rows"], "revenue_usd": tot["value"], "revenue_eur": eur["value"]})
    return A.final(f"Shipped revenue in {p['region']}: {f2(eur.v['value'])} EUR ({f2(tot.v['value'])} USD, "
                   f"{tot.v['rows']} orders).")


@task("T02", "Which three products sold the most units in region {region} (all order statuses)? Report product and "
      "units, highest first.", [{"region": "South"}, {"region": "West"}])
def t02(A, p):
    rows = _orders(A, False)
    rows = A.call("filter_rows", f"Keep region {p['region']}", rows=rows, column="region", op="==", value=p["region"])
    agg = A.call("aggregate", "Sum units per product", rows=rows, column="qty", fn="sum", group_by="product")
    top = A.call("sort_rows", "Order products by units, highest first, keep three", rows=agg, by="value",
                 descending=True, limit=3)
    A.call("write_report", "Write the report", title=f"Top products {p['region']}", fields={"top3": top})
    return A.final(f"Top products by units in {p['region']}: "
                   + ", ".join(f"{r['product']} ({r['value']})" for r in top.v) + ".")


@task("T03", "What percentage of the orders in region {region} were returned? " + ORD_RULE,
      [{"region": "North"}, {"region": "West"}], ["order_id"])
def t03(A, p):
    rows = _orders(A, False)
    reg = A.call("filter_rows", f"Keep region {p['region']}", rows=rows, column="region", op="==", value=p["region"])
    reg = A.check(reg, "order_id", ["qty", "unit_price_usd"], what="the orders")
    n = A.call("aggregate", "Count the region's orders", rows=reg, column="order_id", fn="count")
    ret = A.call("filter_rows", "Keep returned orders", rows=reg, column="status", op="==", value="returned")
    k = A.call("aggregate", "Count the returned orders", rows=ret, column="order_id", fn="count")
    pct = A.call("compute", "Returned orders as a percentage of the region's orders",
                 expr="round(returned / total * 100, 2)", vars={"returned": k["value"], "total": n["value"]})
    A.call("write_report", "Write the report", title=f"Return rate {p['region']}",
           fields={"orders": n["value"], "returned": k["value"], "return_rate_pct": pct["value"]})
    return A.final(f"Return rate in {p['region']}: {f2(pct.v['value'])}% ({k.v['value']} of {n.v['value']} orders).")


@task("T04", "What is the average order amount (qty x unit_price_usd, USD) for products of category {category}? "
      "Product categories come from the products API.", [{"category": "hardware"}, {"category": "electronics"}])
def t04(A, p):
    rows = _orders(A, False)
    prod = A.call("fetch_api", "Get the product catalogue", endpoint="products")
    rows = A.call("join_rows", "Attach the product category to every order", left=rows, right=prod, on="product")
    rows = A.call("filter_rows", f"Keep category {p['category']}", rows=rows, column="category", op="==",
                  value=p["category"])
    rows = A.call("compute", "Add the order amount per row", expr="qty * unit_price_usd", rows=rows, into="amount_usd")
    avg = A.call("aggregate", "Average the order amounts", rows=rows, column="amount_usd", fn="mean")
    A.call("write_report", "Write the report", title=f"Average order {p['category']}",
           fields={"orders": avg["rows"], "average_usd": avg["value"]})
    return A.final(f"Average order amount for {p['category']}: {f2(avg.v['value'])} USD over {avg.v['rows']} orders.")


@task("T05", "What is the total weight, in lb, of all units ordered of product {product}? Unit weights (kg) come "
      "from the products API. " + ORD_RULE, [{"product": "gadget"}, {"product": "sprocket"}], ["order_id"])
def t05(A, p):
    rows = _orders(A, True)
    prod = A.call("fetch_api", "Get the product catalogue", endpoint="products")
    rows = A.call("join_rows", "Attach the unit weight to every order", left=rows, right=prod, on="product")
    rows = A.call("filter_rows", f"Keep product {p['product']}", rows=rows, column="product", op="==", value=p["product"])
    rows = A.call("compute", "Weight per order", expr="qty * weight_kg", rows=rows, into="order_kg")
    kg = A.call("aggregate", "Sum the order weights", rows=rows, column="order_kg", fn="sum")
    lb = A.call("convert_units", "Convert the total from kg to lb", value=kg["value"], from_unit="kg", to_unit="lb")
    A.call("write_report", "Write the report", title=f"Ordered weight {p['product']}",
           fields={"total_kg": kg["value"], "total_lb": lb["value"]})
    return A.final(f"Total ordered weight of {p['product']}: {f2(lb.v['value'])} lb ({f2(kg.v['value'])} kg).")


@task("T06", "What does carrier {carrier} charge for all its shipments together, in USD? The charge is the total "
      "shipped weight in kg times the carrier's rate_usd_per_kg from the carriers API. " + SHP_RULE,
      [{"carrier": "Alpha"}, {"carrier": "Coast"}], ["shipment_id"])
def t06(A, p):
    rows = A.call("read_csv", "Load the shipments file", path="data/shipments.csv")
    rows = A.call("filter_rows", f"Keep carrier {p['carrier']}", rows=rows, column="carrier", op="==", value=p["carrier"])
    rows = A.check(rows, "shipment_id", ["weight_lb"], what="the shipments")
    lb = A.call("aggregate", "Sum the shipped weight", rows=rows, column="weight_lb", fn="sum")
    kg = A.call("convert_units", "Convert the total weight from lb to kg", value=lb["value"], from_unit="lb", to_unit="kg")
    rate = A.call("fetch_api", "Get the carrier's rate", endpoint="carriers", key=p["carrier"])
    cost = A.call("compute", "Weight in kg times the rate per kg", expr="round(kg * rate, 2)",
                  vars={"kg": kg["value"], "rate": rate["rate_usd_per_kg"]})
    A.call("write_report", "Write the report", title=f"Carrier charge {p['carrier']}",
           fields={"shipments": lb["rows"], "weight_kg": kg["value"], "charge_usd": cost["value"]})
    return A.final(f"{p['carrier']} charge: {f2(cost.v['value'])} USD for {f2(kg.v['value'])} kg in "
                   f"{lb.v['rows']} shipments.")


@task("T07", "Which carrier has the {which} mean shipment distance, and what is that distance in km?",
      [{"which": "longest"}, {"which": "shortest"}])
def t07(A, p):
    rows = A.call("read_csv", "Load the shipments file", path="data/shipments.csv")
    agg = A.call("aggregate", "Mean distance per carrier", rows=rows, column="distance_mi", fn="mean", group_by="carrier")
    top = A.call("sort_rows", f"Order carriers by mean distance and keep the {p['which']}", rows=agg, by="value",
                 descending=p["which"] == "longest", limit=1)
    km = A.call("convert_units", "Convert that mean distance from miles to km", value=top[0]["value"],
                from_unit="mi", to_unit="km")
    A.call("write_report", "Write the report", title=f"Carrier with {p['which']} mean distance",
           fields={"carrier": top[0]["carrier"], "mean_distance_km": km["value"]})
    return A.final(f"{top.v[0]['carrier']} has the {p['which']} mean shipment distance: {f2(km.v['value'])} km.")


@task("T08", "What is the total shipped weight, in kg, of shipments that belong to orders from region {region}? "
      + ORD_RULE + " " + SHP_RULE, [{"region": "South"}, {"region": "East"}], ["order_id", "shipment_id"])
def t08(A, p):
    orders = _orders(A, True)
    ships = A.call("read_csv", "Load the shipments file", path="data/shipments.csv")
    ships = A.check(ships, "shipment_id", ["weight_lb"], what="the shipments")
    rows = A.call("join_rows", "Attach the order to every shipment", left=ships, right=orders, on="order_id")
    rows = A.call("filter_rows", f"Keep region {p['region']}", rows=rows, column="region", op="==", value=p["region"])
    lb = A.call("aggregate", "Sum the shipped weight", rows=rows, column="weight_lb", fn="sum")
    kg = A.call("convert_units", "Convert the total from lb to kg", value=lb["value"], from_unit="lb", to_unit="kg")
    A.call("write_report", "Write the report", title=f"Shipped weight {p['region']}",
           fields={"shipments": lb["rows"], "weight_kg": kg["value"]})
    return A.final(f"Shipped weight for {p['region']}: {f2(kg.v['value'])} kg in {lb.v['rows']} shipments.")


@task("T09", "What is the mean temperature at station {station}, in degrees Celsius? " + SEN_RULE,
      [{"station": "ST1"}, {"station": "ST2"}], ["reading_id"])
def t09(A, p):
    rows = _sensors(A)
    rows = A.call("filter_rows", f"Keep station {p['station']}", rows=rows, column="station", op="==", value=p["station"])
    mean = A.call("aggregate", "Mean temperature in Fahrenheit", rows=rows, column="temp_f", fn="mean")
    c = A.call("convert_units", "Convert the mean from Fahrenheit to Celsius", value=mean["value"], from_unit="f",
               to_unit="c")
    A.call("write_report", "Write the report", title=f"Mean temperature {p['station']}",
           fields={"readings": mean["rows"], "mean_c": c["value"]})
    return A.final(f"Mean temperature at {p['station']}: {f2(c.v['value'])} C over {mean.v['rows']} readings.")


@task("T10", "On which day was station {station} hottest, and what was that temperature in degrees Celsius? "
      + SEN_RULE, [{"station": "ST2"}, {"station": "ST3"}], ["reading_id"])
def t10(A, p):
    rows = _sensors(A)
    rows = A.call("filter_rows", f"Keep station {p['station']}", rows=rows, column="station", op="==", value=p["station"])
    top = A.call("sort_rows", "Order by temperature, hottest first, keep one", rows=rows, by="temp_f",
                 descending=True, limit=1)
    c = A.call("convert_units", "Convert that temperature from Fahrenheit to Celsius", value=top[0]["temp_f"],
               from_unit="f", to_unit="c")
    A.call("write_report", "Write the report", title=f"Hottest day {p['station']}",
           fields={"day": top[0]["day"], "temp_c": c["value"]})
    return A.final(f"{p['station']} was hottest on day {top.v[0]['day']}: {f2(c.v['value'])} C.")


@task("T11", "How many readings at station {station} were above the heat alert threshold? The threshold "
      "(heat_alert_c, degrees Celsius) comes from the thresholds API; the readings are in Fahrenheit. " + SEN_RULE,
      [{"station": "ST1"}, {"station": "ST3"}], ["reading_id"])
def t11(A, p):
    rows = _sensors(A)
    thr = A.call("fetch_api", "Get the heat alert threshold", endpoint="thresholds", key="heat_alert_c")
    f = A.call("convert_units", "Convert the threshold from Celsius to Fahrenheit", value=thr["value"],
               from_unit="c", to_unit="f")
    rows = A.call("filter_rows", f"Keep station {p['station']}", rows=rows, column="station", op="==", value=p["station"])
    hot = A.call("filter_rows", "Keep readings above the threshold", rows=rows, column="temp_f", op=">", value=f["value"])
    n = A.call("aggregate", "Count them", rows=hot, column="reading_id", fn="count")
    A.call("write_report", "Write the report", title=f"Heat alerts {p['station']}",
           fields={"threshold_f": f["value"], "readings_above": n["value"]})
    return A.final(f"{n.v['value']} readings at {p['station']} were above the heat alert threshold "
                   f"({f2(f.v['value'])} F).")


@task("T12", "What is the mean salary in department {dept}, in USD? Use the EUR_USD rate from the fx_rates API.",
      [{"dept": "Eng"}, {"dept": "Sales"}])
def t12(A, p):
    rows = A.call("read_csv", "Load the employee list", path="data/employees.csv")
    rows = A.call("filter_rows", f"Keep department {p['dept']}", rows=rows, column="dept", op="==", value=p["dept"])
    mean = A.call("aggregate", "Mean salary in EUR", rows=rows, column="salary_eur", fn="mean")
    fx = A.call("fetch_api", "Get the EUR to USD rate", endpoint="fx_rates", key="EUR_USD")
    usd = A.call("compute", "Convert the mean salary to USD", expr="round(mean * rate, 2)",
                 vars={"mean": mean["value"], "rate": fx["value"]})
    A.call("write_report", "Write the report", title=f"Mean salary {p['dept']}",
           fields={"employees": mean["rows"], "mean_eur": mean["value"], "mean_usd": usd["value"]})
    return A.final(f"Mean salary in {p['dept']}: {f2(usd.v['value'])} USD ({f2(mean.v['value'])} EUR, "
                   f"{mean.v['rows']} employees).")


@task("T13", "How much of its budget does department {dept} have left after payroll (budget_eur from the "
      "departments API minus the sum of salaries), in EUR? " + EMP_RULE, [{"dept": "Ops"}, {"dept": "Support"}],
      ["emp_id"])
def t13(A, p):
    rows = A.call("read_csv", "Load the employee list", path="data/employees.csv")
    rows = A.check(rows, "emp_id", ["salary_eur"], what="the employee list")
    pay = A.call("aggregate", "Payroll per department", rows=rows, column="salary_eur", fn="sum", group_by="dept")
    bud = A.call("fetch_api", "Get the department budgets", endpoint="departments")
    both = A.call("join_rows", "Put payroll and budget side by side", left=pay, right=bud, on="dept")
    one = A.call("filter_rows", f"Keep department {p['dept']}", rows=both, column="dept", op="==", value=p["dept"])
    left = A.call("compute", "Budget minus payroll", expr="budget - payroll",
                  vars={"budget": one[0]["budget_eur"], "payroll": one[0]["value"]})
    A.call("write_report", "Write the report", title=f"Budget left {p['dept']}",
           fields={"payroll_eur": one[0]["value"], "budget_eur": one[0]["budget_eur"], "left_eur": left["value"]})
    return A.final(f"{p['dept']} has {f2(left.v['value'])} EUR of budget left after a payroll of "
                   f"{f2(one.v[0]['value'])} EUR.")


@task("T14", "Who is the longest-serving employee in the {office} office, and what is their salary in GBP? Use the "
      "EUR_GBP rate from the fx_rates API.", [{"office": "Lisbon"}, {"office": "Tartu"}])
def t14(A, p):
    rows = A.call("read_csv", "Load the employee list", path="data/employees.csv")
    rows = A.call("filter_rows", f"Keep the {p['office']} office", rows=rows, column="office", op="==", value=p["office"])
    top = A.call("sort_rows", "Order by years of service, longest first, keep one", rows=rows, by="years",
                 descending=True, limit=1)
    fx = A.call("fetch_api", "Get the EUR to GBP rate", endpoint="fx_rates", key="EUR_GBP")
    gbp = A.call("compute", "Convert the salary to GBP", expr="round(salary * rate, 2)",
                 vars={"salary": top[0]["salary_eur"], "rate": fx["value"]})
    A.call("write_report", "Write the report", title=f"Longest serving {p['office']}",
           fields={"emp_id": top[0]["emp_id"], "years": top[0]["years"], "salary_gbp": gbp["value"]})
    return A.final(f"Longest-serving in {p['office']}: {top.v[0]['emp_id']} ({top.v[0]['years']} years), salary "
                   f"{f2(gbp.v['value'])} GBP.")


@task("T15", "What is the gap between the highest and the lowest salary in department {dept}, in EUR? " + EMP_RULE,
      [{"dept": "Eng"}, {"dept": "Support"}], ["emp_id"])
def t15(A, p):
    rows = A.call("read_csv", "Load the employee list", path="data/employees.csv")
    rows = A.call("filter_rows", f"Keep department {p['dept']}", rows=rows, column="dept", op="==", value=p["dept"])
    rows = A.check(rows, "emp_id", ["salary_eur"], what="the employee list")
    hi = A.call("aggregate", "Highest salary", rows=rows, column="salary_eur", fn="max")
    lo = A.call("aggregate", "Lowest salary", rows=rows, column="salary_eur", fn="min")
    gap = A.call("compute", "Highest minus lowest", expr="high - low", vars={"high": hi["value"], "low": lo["value"]})
    A.call("write_report", "Write the report", title=f"Salary gap {p['dept']}",
           fields={"highest_eur": hi["value"], "lowest_eur": lo["value"], "gap_eur": gap["value"]})
    return A.final(f"Salary gap in {p['dept']}: {f2(gap.v['value'])} EUR (highest {f2(hi.v['value'])}, lowest "
                   f"{f2(lo.v['value'])}).")


@task("T16", "What percentage of the employees in department {dept} have at least {years} years of service?",
      [{"dept": "Ops", "years": 8}, {"dept": "Sales", "years": 10}])
def t16(A, p):
    rows = A.call("read_csv", "Load the employee list", path="data/employees.csv")
    rows = A.call("filter_rows", f"Keep department {p['dept']}", rows=rows, column="dept", op="==", value=p["dept"])
    n = A.call("aggregate", "Count the department's employees", rows=rows, column="emp_id", fn="count")
    sen = A.call("filter_rows", f"Keep employees with at least {p['years']} years", rows=rows, column="years",
                 op=">=", value=p["years"])
    k = A.call("aggregate", "Count them", rows=sen, column="emp_id", fn="count")
    pct = A.call("compute", "Share of the department, in percent", expr="round(senior / total * 100, 2)",
                 vars={"senior": k["value"], "total": n["value"]})
    A.call("write_report", "Write the report", title=f"Seniority {p['dept']}",
           fields={"employees": n["value"], "senior": k["value"], "share_pct": pct["value"]})
    return A.final(f"{f2(pct.v['value'])}% of {p['dept']} ({k.v['value']} of {n.v['value']}) have at least "
                   f"{p['years']} years of service.")


@task("T17", "What is the stock value (on_hand x unit_cost_usd) of warehouse {wh}, in EUR? Use the USD_EUR rate "
      "from the fx_rates API. " + INV_RULE, [{"wh": "W1"}, {"wh": "W2"}], ["sku"])
def t17(A, p):
    rows = A.call("read_csv", "Load the inventory", path="data/inventory.csv")
    rows = A.check(rows, "sku", ["on_hand", "unit_cost_usd"], what="the inventory")
    rows = A.call("filter_rows", f"Keep warehouse {p['wh']}", rows=rows, column="warehouse", op="==", value=p["wh"])
    rows = A.call("compute", "Stock value per SKU", expr="on_hand * unit_cost_usd", rows=rows, into="value_usd")
    tot = A.call("aggregate", "Sum the stock values", rows=rows, column="value_usd", fn="sum")
    fx = A.call("fetch_api", "Get the USD to EUR rate", endpoint="fx_rates", key="USD_EUR")
    eur = A.call("compute", "Convert the total to EUR", expr="round(total * rate, 2)",
                 vars={"total": tot["value"], "rate": fx["value"]})
    A.call("write_report", "Write the report", title=f"Stock value {p['wh']}",
           fields={"skus": tot["rows"], "value_usd": tot["value"], "value_eur": eur["value"]})
    return A.final(f"Stock value of {p['wh']}: {f2(eur.v['value'])} EUR ({f2(tot.v['value'])} USD, "
                   f"{tot.v['rows']} SKUs).")


@task("T18", "How many SKUs in warehouse {wh} are below their reorder level, and how many units are they short "
      "in total (reorder_level minus on_hand)?", [{"wh": "W1"}, {"wh": "W2"}])
def t18(A, p):
    rows = A.call("read_csv", "Load the inventory", path="data/inventory.csv")
    rows = A.call("filter_rows", f"Keep warehouse {p['wh']}", rows=rows, column="warehouse", op="==", value=p["wh"])
    rows = A.call("compute", "Units short per SKU", expr="reorder_level - on_hand", rows=rows, into="short")
    low = A.call("filter_rows", "Keep SKUs that are short", rows=rows, column="short", op=">", value=0)
    n = A.call("aggregate", "Count the short SKUs", rows=low, column="sku", fn="count")
    tot = A.call("aggregate", "Sum the units short", rows=low, column="short", fn="sum")
    A.call("write_report", "Write the report", title=f"Reorder list {p['wh']}",
           fields={"skus_below_level": n["value"], "units_short": tot["value"]})
    return A.final(f"{n.v['value']} SKUs in {p['wh']} are below their reorder level, short by {tot.v['value']} "
                   f"units in total.")


@task("T19", "What percentage of its capacity (from the warehouses API) does warehouse {wh} use, counting units on "
      "hand? " + INV_RULE, [{"wh": "W1"}, {"wh": "W2"}], ["sku"])
def t19(A, p):
    rows = A.call("read_csv", "Load the inventory", path="data/inventory.csv")
    rows = A.check(rows, "sku", ["on_hand", "unit_cost_usd"], what="the inventory")
    agg = A.call("aggregate", "Units on hand per warehouse", rows=rows, column="on_hand", fn="sum", group_by="warehouse")
    cap = A.call("fetch_api", "Get the warehouse capacities", endpoint="warehouses")
    both = A.call("join_rows", "Put units and capacity side by side", left=agg, right=cap, on="warehouse")
    one = A.call("filter_rows", f"Keep warehouse {p['wh']}", rows=both, column="warehouse", op="==", value=p["wh"])
    pct = A.call("compute", "Units on hand as a percentage of capacity", expr="round(units / capacity * 100, 2)",
                 vars={"units": one[0]["value"], "capacity": one[0]["capacity"]})
    A.call("write_report", "Write the report", title=f"Utilisation {p['wh']}",
           fields={"units": one[0]["value"], "capacity": one[0]["capacity"], "used_pct": pct["value"]})
    return A.final(f"{p['wh']} uses {f2(pct.v['value'])}% of its capacity ({one.v[0]['value']} of "
                   f"{one.v[0]['capacity']} units).")


@task("T20", "Which SKU in warehouse {wh} has the highest stock value (on_hand x unit_cost_usd), and what share of "
      "the warehouse's total stock value is it?", [{"wh": "W1"}, {"wh": "W2"}])
def t20(A, p):
    rows = A.call("read_csv", "Load the inventory", path="data/inventory.csv")
    rows = A.call("filter_rows", f"Keep warehouse {p['wh']}", rows=rows, column="warehouse", op="==", value=p["wh"])
    rows = A.call("compute", "Stock value per SKU", expr="on_hand * unit_cost_usd", rows=rows, into="value_usd")
    top = A.call("sort_rows", "Order by stock value, highest first, keep one", rows=rows, by="value_usd",
                 descending=True, limit=1)
    tot = A.call("aggregate", "Total stock value of the warehouse", rows=rows, column="value_usd", fn="sum")
    pct = A.call("compute", "The top SKU's share of the total, in percent", expr="round(top / total * 100, 2)",
                 vars={"top": top[0]["value_usd"], "total": tot["value"]})
    A.call("write_report", "Write the report", title=f"Most valuable SKU {p['wh']}",
           fields={"sku": top[0]["sku"], "value_usd": top[0]["value_usd"], "share_pct": pct["value"]})
    return A.final(f"Most valuable SKU in {p['wh']}: {top.v[0]['sku']} ({f2(top.v[0]['value_usd'])} USD, "
                   f"{f2(pct.v['value'])}% of the warehouse total).")


@task("T21", "How much did team {team} spend in month {month}, in USD? Use the GBP_USD rate from the fx_rates API. "
      + EXP_RULE, [{"team": "Atlas", "month": 1}, {"team": "Cygnus", "month": 2}], ["expense_id"])
def t21(A, p):
    rows = A.call("read_csv", "Load the expenses", path="data/expenses.csv")
    rows = A.call("filter_rows", f"Keep team {p['team']}", rows=rows, column="team", op="==", value=p["team"])
    rows = A.check(rows, "expense_id", ["amount_gbp"], what="the expenses")
    rows = A.call("filter_rows", f"Keep month {p['month']}", rows=rows, column="month", op="==", value=p["month"])
    tot = A.call("aggregate", "Sum the amounts", rows=rows, column="amount_gbp", fn="sum")
    fx = A.call("fetch_api", "Get the GBP to USD rate", endpoint="fx_rates", key="GBP_USD")
    usd = A.call("compute", "Convert the total to USD", expr="round(total * rate, 2)",
                 vars={"total": tot["value"], "rate": fx["value"]})
    A.call("write_report", "Write the report", title=f"Spend {p['team']} month {p['month']}",
           fields={"expenses": tot["rows"], "total_gbp": tot["value"], "total_usd": usd["value"]})
    return A.final(f"{p['team']} spent {f2(usd.v['value'])} USD in month {p['month']} ({f2(tot.v['value'])} GBP, "
                   f"{tot.v['rows']} expenses).")


@task("T22", "Which expense category did team {team} spend the most on, and how much (GBP)?",
      [{"team": "Borealis"}, {"team": "Atlas"}])
def t22(A, p):
    rows = A.call("read_csv", "Load the expenses", path="data/expenses.csv")
    rows = A.call("filter_rows", f"Keep team {p['team']}", rows=rows, column="team", op="==", value=p["team"])
    agg = A.call("aggregate", "Spend per category", rows=rows, column="amount_gbp", fn="sum", group_by="category")
    top = A.call("sort_rows", "Order categories by spend, highest first, keep one", rows=agg, by="value",
                 descending=True, limit=1)
    A.call("write_report", "Write the report", title=f"Largest category {p['team']}",
           fields={"category": top[0]["category"], "spend_gbp": top[0]["value"]})
    return A.final(f"{p['team']} spent the most on {top.v[0]['category']}: {f2(top.v[0]['value'])} GBP.")


@task("T23", "By what percentage did team {team}'s spend change from month 1 to month 2? " + EXP_RULE,
      [{"team": "Borealis"}, {"team": "Cygnus"}], ["expense_id"])
def t23(A, p):
    rows = A.call("read_csv", "Load the expenses", path="data/expenses.csv")
    rows = A.check(rows, "expense_id", ["amount_gbp"], what="the expenses")
    rows = A.call("filter_rows", f"Keep team {p['team']}", rows=rows, column="team", op="==", value=p["team"])
    m1 = A.call("filter_rows", "Keep month 1", rows=rows, column="month", op="==", value=1)
    s1 = A.call("aggregate", "Month 1 spend", rows=m1, column="amount_gbp", fn="sum")
    m2 = A.call("filter_rows", "Keep month 2", rows=rows, column="month", op="==", value=2)
    s2 = A.call("aggregate", "Month 2 spend", rows=m2, column="amount_gbp", fn="sum")
    pct = A.call("compute", "Change from month 1 to month 2, in percent", expr="round((m2 - m1) / m1 * 100, 2)",
                 vars={"m1": s1["value"], "m2": s2["value"]})
    A.call("write_report", "Write the report", title=f"Spend change {p['team']}",
           fields={"month1_gbp": s1["value"], "month2_gbp": s2["value"], "change_pct": pct["value"]})
    return A.final(f"{p['team']}'s spend changed by {f2(pct.v['value'])}% from month 1 ({f2(s1.v['value'])} GBP) "
                   f"to month 2 ({f2(s2.v['value'])} GBP).")


@task("T24", "How does the average {category} expense compare with the average expense overall? Report both "
      "averages (GBP) and their ratio.", [{"category": "travel"}, {"category": "software"}])
def t24(A, p):
    rows = A.call("read_csv", "Load the expenses", path="data/expenses.csv")
    allm = A.call("aggregate", "Average expense overall", rows=rows, column="amount_gbp", fn="mean")
    cat = A.call("filter_rows", f"Keep category {p['category']}", rows=rows, column="category", op="==",
                 value=p["category"])
    catm = A.call("aggregate", f"Average {p['category']} expense", rows=cat, column="amount_gbp", fn="mean")
    ratio = A.call("compute", "Category average divided by the overall average", expr="round(cat / overall, 3)",
                   vars={"cat": catm["value"], "overall": allm["value"]})
    A.call("write_report", "Write the report", title=f"Average {p['category']} expense",
           fields={"category_avg_gbp": catm["value"], "overall_avg_gbp": allm["value"], "ratio": ratio["value"]})
    return A.final(f"Average {p['category']} expense: {f2(catm.v['value'])} GBP against {f2(allm.v['value'])} GBP "
                   f"overall (ratio {ratio.v['value']:.3f}).")


@task("T25", "What did site {site} pay for electricity over all months, in EUR? The price per kWh comes from the "
      "tariffs API. " + ENE_RULE, [{"site": "A"}, {"site": "C"}], ["reading_id"])
def t25(A, p):
    rows = _energy(A)
    rows = A.call("filter_rows", f"Keep site {p['site']}", rows=rows, column="site", op="==", value=p["site"])
    kwh = A.call("aggregate", "Sum the consumption", rows=rows, column="kwh", fn="sum")
    tar = A.call("fetch_api", "Get the site's tariff", endpoint="tariffs", key=p["site"])
    cost = A.call("compute", "Consumption times the price per kWh", expr="round(kwh * price, 2)",
                  vars={"kwh": kwh["value"], "price": tar["price_eur_per_kwh"]})
    A.call("write_report", "Write the report", title=f"Electricity cost site {p['site']}",
           fields={"readings": kwh["rows"], "kwh": kwh["value"], "cost_eur": cost["value"]})
    return A.final(f"Site {p['site']} paid {f2(cost.v['value'])} EUR for {f2(kwh.v['value'])} kWh "
                   f"({kwh.v['rows']} readings).")


@task("T26", "Which site used the {which} electricity over all months, and how much is that in MJ? " + ENE_RULE,
      [{"which": "most"}, {"which": "least"}], ["reading_id"])
def t26(A, p):
    rows = _energy(A)
    agg = A.call("aggregate", "Consumption per site", rows=rows, column="kwh", fn="sum", group_by="site")
    top = A.call("sort_rows", f"Order sites by consumption and keep the one with the {p['which']}", rows=agg,
                 by="value", descending=p["which"] == "most", limit=1)
    mj = A.call("convert_units", "Convert that consumption from kWh to MJ", value=top[0]["value"], from_unit="kwh",
                to_unit="mj")
    A.call("write_report", "Write the report", title=f"Site with the {p['which']} consumption",
           fields={"site": top[0]["site"], "kwh": top[0]["value"], "mj": mj["value"]})
    return A.final(f"Site {top.v[0]['site']} used the {p['which']}: {f2(mj.v['value'])} MJ "
                   f"({f2(top.v[0]['value'])} kWh).")


@task("T27", "By how much does site {site}'s mean monthly consumption differ from the target (monthly_kwh_target "
      "from the thresholds API), in kWh? " + ENE_RULE, [{"site": "B"}, {"site": "A"}], ["reading_id"])
def t27(A, p):
    rows = _energy(A)
    rows = A.call("filter_rows", f"Keep site {p['site']}", rows=rows, column="site", op="==", value=p["site"])
    mean = A.call("aggregate", "Mean monthly consumption", rows=rows, column="kwh", fn="mean")
    thr = A.call("fetch_api", "Get the monthly target", endpoint="thresholds", key="monthly_kwh_target")
    diff = A.call("compute", "Mean minus target", expr="round(mean - target, 2)",
                  vars={"mean": mean["value"], "target": thr["value"]})
    A.call("write_report", "Write the report", title=f"Consumption against target site {p['site']}",
           fields={"mean_kwh": mean["value"], "target_kwh": thr["value"], "difference_kwh": diff["value"]})
    return A.final(f"Site {p['site']}'s mean monthly consumption is {f2(mean.v['value'])} kWh, "
                   f"{f2(diff.v['value'])} kWh against the target of {thr.v['value']} kWh.")


@task("T28", "How far did {runner} run in total, in km, and what was the average pace in minutes per km?",
      [{"runner": "Ines"}, {"runner": "Otto"}])
def t28(A, p):
    rows = A.call("read_csv", "Load the runs", path="data/runs.csv")
    rows = A.call("filter_rows", f"Keep {p['runner']}'s runs", rows=rows, column="runner", op="==", value=p["runner"])
    mi = A.call("aggregate", "Total distance in miles", rows=rows, column="distance_mi", fn="sum")
    km = A.call("convert_units", "Convert the distance from miles to km", value=mi["value"], from_unit="mi", to_unit="km")
    mins = A.call("aggregate", "Total running time", rows=rows, column="time_min", fn="sum")
    pace = A.call("compute", "Minutes per km", expr="round(minutes / km, 2)",
                  vars={"minutes": mins["value"], "km": km["value"]})
    A.call("write_report", "Write the report", title=f"Running summary {p['runner']}",
           fields={"runs": mi["rows"], "distance_km": km["value"], "pace_min_per_km": pace["value"]})
    return A.final(f"{p['runner']} ran {f2(km.v['value'])} km in {mi.v['rows']} runs at {f2(pace.v['value'])} "
                   f"min/km.")


@task("T29", "Which run in week {week} had the highest average speed, and what was that speed in km/h? " + RUN_RULE,
      [{"week": 1}, {"week": 2}], ["run_id"])
def t29(A, p):
    rows = A.call("read_csv", "Load the runs", path="data/runs.csv")
    rows = A.call("filter_rows", f"Keep week {p['week']}", rows=rows, column="week", op="==", value=p["week"])
    rows = A.check(rows, "run_id", ["distance_mi", "time_min"], what="the runs")
    rows = A.call("compute", "Average speed per run in mph", expr="distance_mi / time_min * 60", rows=rows, into="mph")
    top = A.call("sort_rows", "Order by speed, fastest first, keep one", rows=rows, by="mph", descending=True, limit=1)
    kmh = A.call("convert_units", "Convert that speed from mph to km/h", value=top[0]["mph"], from_unit="mph",
                 to_unit="kmh")
    A.call("write_report", "Write the report", title=f"Fastest run week {p['week']}",
           fields={"run_id": top[0]["run_id"], "runner": top[0]["runner"], "speed_kmh": kmh["value"]})
    return A.final(f"Fastest run in week {p['week']}: {top.v[0]['run_id']} by {top.v[0]['runner']} at "
                   f"{f2(kmh.v['value'])} km/h.")


@task("T30", "How many km more (or fewer) did {runner} run in week 2 than in week 1?",
      [{"runner": "Tomas"}, {"runner": "Mirela"}])
def t30(A, p):
    rows = A.call("read_csv", "Load the runs", path="data/runs.csv")
    rows = A.call("filter_rows", f"Keep {p['runner']}'s runs", rows=rows, column="runner", op="==", value=p["runner"])
    w1 = A.call("filter_rows", "Keep week 1", rows=rows, column="week", op="==", value=1)
    d1 = A.call("aggregate", "Week 1 distance in miles", rows=w1, column="distance_mi", fn="sum")
    w2 = A.call("filter_rows", "Keep week 2", rows=rows, column="week", op="==", value=2)
    d2 = A.call("aggregate", "Week 2 distance in miles", rows=w2, column="distance_mi", fn="sum")
    diff = A.call("compute", "Week 2 minus week 1", expr="week2 - week1", vars={"week1": d1["value"], "week2": d2["value"]})
    km = A.call("convert_units", "Convert the difference from miles to km", value=diff["value"], from_unit="mi",
                to_unit="km")
    A.call("write_report", "Write the report", title=f"Weekly change {p['runner']}",
           fields={"week1_mi": d1["value"], "week2_mi": d2["value"], "change_km": km["value"]})
    return A.final(f"{p['runner']}'s distance changed by {f2(km.v['value'])} km from week 1 to week 2 "
                   f"({f2(d1.v['value'])} then {f2(d2.v['value'])} miles).")


TOOL_DOC = {name: " ".join((fn.__doc__ or "").split()) for name, fn in TOOLS.items()}
TOOL_DOC["_references"] = ('A step input may refer to an earlier step\'s output: "$3" is the output of step 3, '
                           '"$3.value" and "$5[0].total" are parts of it. Numbers are rounded to %d decimals.' % ND)


def run_plan(data_dir: Path, tid: str, variant: int, seed: int, fault: Fault | None = None):
    """(agent, task text, final) for one execution of a task variant."""
    t = TASKS[tid]
    p = t["variants"][variant]
    A = Agent(data_dir, seed, fault)
    final = t["plan"](A, p)
    return A, t["text"].format(**p), final
