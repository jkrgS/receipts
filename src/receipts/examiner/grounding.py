"""Grounding: a verdict may only cite lines that are in the evidence, quoted exactly."""

from collections.abc import Sequence

from pydantic_ai import ModelRetry, RunContext

from receipts.examiner.schema import Citation, ExamContext, Excerpt, Verdict


def _squash_spaces(text: str) -> str:
    return " ".join(text.split())


def _find_line(citation: Citation, evidence: Sequence[Excerpt]) -> str | None:
    """Return the text of the cited line, or None when no excerpt holds it."""
    for excerpt in evidence:
        index = citation.line - excerpt.line_start
        if excerpt.path == citation.path and 0 <= index < len(excerpt.lines):
            return excerpt.lines[index]
    return None


def check_citations(citations: Sequence[Citation], evidence: Sequence[Excerpt]) -> list[str]:
    """Return one problem for each citation that is not an exact quote of an evidence line."""
    problems = []
    for citation in citations:
        where = f"{citation.path}:{citation.line}"
        if (text := _find_line(citation, evidence)) is None:
            problems.append(f"{where} is not in the evidence")
        elif _squash_spaces(citation.quote) not in _squash_spaces(text):
            problems.append(f"{where} does not contain {citation.quote!r}")
    return problems


def validate_verdict(ctx: RunContext[ExamContext], verdict: Verdict) -> Verdict:
    """Ask the model to retry a verdict whose citations or level don't hold up."""
    if problems := check_citations(verdict.citations, ctx.deps.evidence):
        raise ModelRetry(
            "Your citations must quote the numbered evidence exactly: " + "; ".join(problems)
        )
    if verdict.outcome == "pass" and verdict.demonstrated_level < ctx.deps.level:
        raise ModelRetry(f"A pass needs a demonstrated_level of {ctx.deps.level} or more.")
    return verdict
