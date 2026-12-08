"""Running detectors over the files a commit changed, and turning matches into hits."""

import ast
import warnings
from bisect import bisect_left, bisect_right
from collections.abc import Collection, Iterator

from receipts.domain.hits import Hit
from receipts.evidence._diff import Commit, FileChange
from receipts.evidence.detectors.files import is_dockerfile
from receipts.evidence.detectors.framework import (
    COMMIT_REGISTRY,
    REGISTRY,
    Detector,
    FileContext,
    Match,
    get_file_name,
)
from receipts.evidence.redact import redact

_MAX_HIT_LINES = 60
_HASH_COMMENT_SUFFIXES = (".py", ".toml", ".yml", ".yaml", ".sh")


def build_context(path: str, text: str) -> FileContext:
    """Read a file: its lines as git counts them, and its tree if it is Python that parses."""
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return FileContext(path, text, tuple(lines), _parse(text) if path.endswith(".py") else None)


def _parse(text: str) -> ast.Module | None:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        try:
            return ast.parse(text)
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            return None


def run_file(change: FileChange, text: str) -> Iterator[Hit]:
    """Yield a hit for each match of each detector that the commit's added lines earn."""
    context = build_context(change.path, text)
    substantive = _list_substantive_lines(context, change.added)
    added = sorted(change.added)
    for registered in REGISTRY.values():
        if registered.applies_to(change.path):
            for match in registered.find(context):
                if lines := _pick_lines(match, substantive):
                    yield _make_hit(registered, change, context, match, lines, added)


def run_commit(commit: Commit) -> Iterator[Hit]:
    """Yield a hit, on line 1, for each commit detector that the commit's subject satisfies."""
    for registered in COMMIT_REGISTRY.values():
        if registered.matches(commit.subject):
            yield Hit(
                detector=registered.id,
                commit_sha=commit.sha,
                committed_at=commit.committed_at,
                path="",
                line_start=1,
                line_end=1,
                symbol=commit.sha,
                excerpt=redact(commit.subject),
                added=(1,),
            )


def _make_hit(
    registered: Detector,
    change: FileChange,
    context: FileContext,
    match: Match,
    lines: tuple[int, int],
    added: list[int],
) -> Hit:
    start, end = lines
    excerpt = redact("\n".join(context.lines[start - 1 : end]))
    kept = tuple(added[bisect_left(added, start) : bisect_right(added, end)])
    commit = change.commit
    return Hit(
        detector=registered.id,
        commit_sha=commit.sha,
        committed_at=commit.committed_at,
        path=change.path,
        line_start=start,
        line_end=end,
        symbol=match.symbol,
        excerpt=excerpt,
        added=kept,
    )


def _pick_lines(match: Match, substantive: list[int]) -> tuple[int, int] | None:
    """Return the lines a hit keeps, or None when the match has no substantive added line."""
    index = bisect_left(substantive, match.line_start)
    if index == len(substantive) or substantive[index] > match.line_end:
        return None
    first = substantive[index]
    if first < match.line_start + _MAX_HIT_LINES:
        return match.line_start, min(match.line_end, match.line_start + _MAX_HIT_LINES - 1)
    return first, min(match.line_end, first + _MAX_HIT_LINES - 1)


def _list_substantive_lines(context: FileContext, added: Collection[int]) -> list[int]:
    """Return, sorted, the added lines that are not blank, comments or docstrings."""
    prefix = _get_comment_prefix(context.path)
    docstrings = _list_docstring_lines(context.tree) if context.tree else frozenset()
    lines = context.lines
    return sorted(
        number
        for number in added
        if 1 <= number <= len(lines)
        and number not in docstrings
        and (text := lines[number - 1].strip())
        and not (prefix and text.startswith(prefix))
    )


def _get_comment_prefix(path: str) -> str | None:
    name = get_file_name(path)
    if name.endswith(".sql"):
        return "--"
    if name.endswith(_HASH_COMMENT_SUFFIXES) or name == ".gitignore" or is_dockerfile(path):
        return "#"
    return None


def _list_docstring_lines(tree: ast.Module) -> frozenset[int]:
    """Return the lines of every docstring: a module, class or function's first string statement."""
    lines: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        first = node.body[0] if node.body else None
        if (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            lines.update(range(first.lineno, (first.end_lineno or first.lineno) + 1))
    return frozenset(lines)
