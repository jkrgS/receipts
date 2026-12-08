"""Grounding: a verdict may only cite lines that are in the evidence, quoted exactly."""

from collections.abc import Sequence

from pydantic_ai import ModelRetry, RunContext

from receipts.examiner.schema import (
    Citation,
    ExamContext,
    Excerpt,
    Grade,
    Question,
    Verdict,
)


def norm(text: str) -> str:
    """Return the text with every run of whitespace squashed into one space."""
    return " ".join(text.split())


def find_excerpt(citation: Citation, evidence: Sequence[Excerpt]) -> Excerpt | None:
    """Return the first excerpt whose cited line holds the quote, or None when none does."""
    wanted = norm(citation.quote)
    return next(
        (
            excerpt
            for excerpt in _list_containing(citation, evidence)
            if wanted in norm(excerpt.lines[citation.line - excerpt.line_start])
        ),
        None,
    )


def check_citations(citations: Sequence[Citation], evidence: Sequence[Excerpt]) -> list[str]:
    """Return one problem for each citation that is not an exact quote of an evidence line."""
    problems = []
    for citation in citations:
        if find_excerpt(citation, evidence) is not None:
            continue
        where = f"{citation.path}:{citation.line}"
        if _list_containing(citation, evidence):
            problems.append(f"{where} does not contain {citation.quote!r}")
        else:
            problems.append(f"{where} is not in the evidence")
    return problems


def _list_containing(citation: Citation, evidence: Sequence[Excerpt]) -> list[Excerpt]:
    """Return the excerpts on the citation's path that contain its line, in order."""
    return [
        excerpt
        for excerpt in evidence
        if excerpt.path == citation.path
        and 0 <= citation.line - excerpt.line_start < len(excerpt.lines)
    ]


def validate_verdict(ctx: RunContext[ExamContext], verdict: Verdict) -> Verdict:
    """Ask the model to retry a verdict whose citations or level don't hold up."""
    if problems := check_citations(verdict.citations, ctx.deps.evidence):
        raise ModelRetry(
            "Your citations must quote the numbered evidence exactly: " + "; ".join(problems)
        )
    if verdict.outcome == "pass" and verdict.demonstrated_level < ctx.deps.level:
        raise ModelRetry(f"A pass needs a demonstrated_level of {ctx.deps.level} or more.")
    return verdict


def validate_question(ctx: RunContext[ExamContext], question: Question) -> Question:
    """Ask the model to retry a question whose focus isn't a quoted line the developer wrote."""
    focus = question.focus
    problems = check_citations([focus], ctx.deps.evidence)
    excerpt = find_excerpt(focus, ctx.deps.evidence)
    if excerpt is not None and focus.line not in excerpt.added:
        problems.append(f"{focus.path}:{focus.line} is not a line they wrote")
    if problems:
        raise ModelRetry(
            "Your focus must quote a numbered line they wrote, exactly: " + "; ".join(problems)
        )
    return question


def validate_grade(grade: Grade) -> Grade:
    """Ask the model to retry a pass that lists missed points."""
    if grade.outcome == "pass" and grade.missed_points:
        raise ModelRetry(
            "A pass misses no key point: leave missed_points empty, or lower the outcome."
        )
    return grade
