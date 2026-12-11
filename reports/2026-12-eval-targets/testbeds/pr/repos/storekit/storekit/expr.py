"""Evaluate a formula typed by a user, without eval()."""

from __future__ import annotations

import ast
import operator

MAX_LEN = 200
_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def evaluate(text: str) -> float:
    """The value of an arithmetic expression: numbers, + - * /, unary minus and parentheses. Anything else (names,
    calls, attributes, strings) is a ValueError, and so are a formula longer than MAX_LEN, a syntax error and a
    division by zero. The formula comes from a form field, so it must never run code or run long."""
    if len(text) > MAX_LEN:
        raise ValueError("formula too long")
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except SyntaxError:
        raise ValueError(f"not a formula: {text!r}") from None
    return _value(tree.body)


def _value(node: ast.AST):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        value = _value(node.operand)
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        left, right = _value(node.left), _value(node.right)
        try:
            return _BINARY[type(node.op)](left, right)
        except ZeroDivisionError:
            raise ValueError("division by zero") from None
    raise ValueError(f"not allowed in a formula: {type(node).__name__}")
