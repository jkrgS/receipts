"""Helpers the syntax tests share: parse a source text into one node."""

import ast


def parse_expression(source: str) -> ast.expr:
    """Parse a source text that is one expression."""
    return ast.parse(source, mode="eval").body


def first_function(source: str) -> ast.FunctionDef | ast.AsyncFunctionDef:
    """Parse a source text whose first statement is a function, and return that function."""
    node = ast.parse(source).body[0]
    assert isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    return node
