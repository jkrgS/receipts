"""Detectors for pandas code."""

import ast
from collections.abc import Iterator
from typing import TypeGuard

from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.scopes import (
    walk_scoped,
)
from receipts.evidence.detectors.syntax import (
    calls_method,
    get_receiver,
    imports,
    is_call_of,
    match_calls,
    match_statement,
    order_matches,
)

_AGGREGATIONS = frozenset(
    {"sum", "mean", "count", "min", "max", "median", "size", "agg", "aggregate", "apply"}
)


@detector("pandas.dataframe", description="a DataFrame built or read with pandas")
def find_dataframes(context: FileContext) -> Iterator[Match]:
    """Match a call that reads or builds a DataFrame, in a file that imports pandas."""
    if context.tree is not None and imports(context.tree, "pandas"):
        yield from match_calls(context.tree, "read_csv", "read_json", "read_parquet", "DataFrame")


@detector("pandas.groupby", description="an aggregation of grouped rows")
def find_groupbys(context: FileContext) -> Iterator[Match]:
    """Match an aggregation called on a `groupby(…)` result, through at most one subscript."""
    tree = context.tree
    if tree is not None and imports(tree, "pandas"):
        yield from order_matches(
            match_statement(node, scope)
            for node, scope in walk_scoped(tree)
            if _is_group_aggregation(node)
        )


def _is_group_aggregation(node: ast.AST) -> TypeGuard[ast.Call]:
    if not calls_method(node, *_AGGREGATIONS):
        return False
    grouped = get_receiver(node)
    if isinstance(grouped, ast.Subscript):
        grouped = grouped.value
    return grouped is not None and is_call_of(grouped, "groupby")


@detector("pandas.merge", description="a merge of two DataFrames")
def find_merges(context: FileContext) -> Iterator[Match]:
    """Match a call of `merge(…)` in a file that imports pandas."""
    if context.tree is not None and imports(context.tree, "pandas"):
        yield from match_calls(context.tree, "merge")
