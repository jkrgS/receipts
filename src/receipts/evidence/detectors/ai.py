"""Detectors for AI code: LLM calls, typed output, failure handling and retrieval."""

import ast
from collections.abc import Iterator
from typing import TypeGuard

from receipts.evidence.detectors.bindings import Resolver, walk_bound
from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.syntax import (
    FUNCTIONS,
    find_import_nodes,
    format_dotted,
    imports,
    is_call_of,
    is_named,
    match_calls,
    match_definition,
    match_statement,
    order_matches,
    walk_scoped,
)

_LLM_PACKAGES = ("anthropic", "openai", "pydantic_ai")
_LLM_PREFIXES = tuple(f"{package}." for package in _LLM_PACKAGES)
_LLM_CALLS = ("messages.create", "responses.create", "chat.completions.create")
_OPENAI_CALLS = ("responses.create", "chat.completions.create")
_TYPED_CALLS = (*_OPENAI_CALLS, "responses.parse", "chat.completions.parse")
_TYPED_KEYWORDS = frozenset({"response_format", "text_format"})
_AGENT_RUNS = frozenset({"run", "run_sync", "run_stream"})
_FALLBACKS = ("ModelFallback", "FallbackModel")
_VECTOR_PACKAGES = ("chromadb", "faiss", "lancedb", "qdrant_client", "pgvector")


@detector("ai.llm_call", description="a call to an LLM API or an agent run")
def find_llm_calls(context: FileContext) -> Iterator[Match]:
    """Match an SDK `create(…)` call or an agent run, in a file that imports an LLM package."""
    tree = context.tree
    if tree is None or next(find_import_nodes(tree, *_LLM_PACKAGES), None) is None:
        return
    scopes = {id(node): scope for node, scope in walk_scoped(tree)}
    runs = (
        match_statement(node, scopes[id(node)])
        for node, resolve in walk_bound(tree, _read_agent)
        if _is_agent_run(node, resolve)
    )
    yield from order_matches([*match_calls(tree, *_LLM_CALLS), *runs])


def _read_agent(value: ast.expr) -> ast.Call | None:
    return value if isinstance(value, ast.Call) and is_named(value, "Agent") else None


def _is_agent_run(node: ast.AST, resolve: Resolver[ast.Call]) -> TypeGuard[ast.Call]:
    if not (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in _AGENT_RUNS
    ):
        return False
    owner = node.func.value
    if isinstance(owner, ast.Name):
        return resolve(owner.id) is not None
    return is_call_of(owner, "Agent")


@detector("ai.openai_call", description="a call to the OpenAI API")
def find_openai_calls(context: FileContext) -> Iterator[Match]:
    """Match a `responses.create(…)` or `chat.completions.create(…)` call in an openai file."""
    if context.tree is not None and imports(context.tree, "openai"):
        yield from match_calls(context.tree, *_OPENAI_CALLS)


@detector("ai.structured_output", description="an LLM call that returns a typed result")
def find_structured_outputs(context: FileContext) -> Iterator[Match]:
    """Match an `Agent(…)` with `output_type`, or an openai call with a typed-output keyword."""
    tree = context.tree
    if tree is None:
        return
    openai = imports(tree, "openai")
    yield from order_matches(
        match_statement(node, scope)
        for node, scope in walk_scoped(tree)
        if isinstance(node, ast.Call) and _is_structured_call(node, openai)
    )


def _is_structured_call(call: ast.Call, openai: bool) -> bool:
    keywords = {keyword.arg for keyword in call.keywords}
    if is_named(call, "Agent"):
        return "output_type" in keywords
    return openai and is_named(call, *_TYPED_CALLS) and not keywords.isdisjoint(_TYPED_KEYWORDS)


@detector("ai.failure_handling", description="error handling around an LLM call, or a fallback")
def find_failure_handling(context: FileContext) -> Iterator[Match]:
    """Match a `try` that handles an LLM package's exception, or a fallback model's use."""
    tree = context.tree
    if tree is None:
        return
    imported = {
        alias.asname or alias.name
        for node in find_import_nodes(tree, *_LLM_PACKAGES)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }
    yield from order_matches(
        match_statement(node, scope)
        for node, scope in walk_scoped(tree)
        if _handles_llm_error(node, imported) or _uses_fallback(node)
    )


def _handles_llm_error(node: ast.AST, imported: set[str]) -> TypeGuard[ast.Try | ast.TryStar]:
    return isinstance(node, ast.Try | ast.TryStar) and any(
        (name := format_dotted(element)).startswith(_LLM_PREFIXES) or name in imported
        for handler in node.handlers
        for element in _list_exception_types(handler)
    )


def _list_exception_types(handler: ast.ExceptHandler) -> list[ast.expr]:
    match handler.type:
        case None:
            return []
        case ast.Tuple(elts=elements):
            return elements
        case expression:
            return [expression]


def _uses_fallback(node: ast.AST) -> TypeGuard[ast.Call | ast.ImportFrom]:
    if isinstance(node, ast.ImportFrom):
        return any(alias.name in _FALLBACKS for alias in node.names)
    return is_call_of(node, *_FALLBACKS)


@detector("rag.retrieval", description="a vector store import or a function that embeds a query")
def find_retrieval(context: FileContext) -> Iterator[Match]:
    """Match a vector store import, or a function named for retrieval that calls an embedder."""
    tree = context.tree
    if tree is None:
        return
    stores = {id(node) for node in find_import_nodes(tree, *_VECTOR_PACKAGES)}
    imported = (
        match_statement(node, scope)
        for node, scope in walk_scoped(tree)
        if isinstance(node, ast.Import | ast.ImportFrom) and id(node) in stores
    )
    functions = (
        match_definition(node)
        for node in ast.walk(tree)
        if isinstance(node, FUNCTIONS)
        and "retriev" in node.name
        and any(
            "embed" in format_dotted(call) for call in ast.walk(node) if isinstance(call, ast.Call)
        )
    )
    yield from order_matches([*imported, *functions])
