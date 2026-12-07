"""Examiner values the tests share: a small excerpt, the context built on it, and a verdict."""

from dataclasses import replace

from receipts.examiner.schema import Citation, ExamContext, Excerpt, Verdict

CODE = ("def add(a: int, b: int) -> int:", "    return a + b")


def make_excerpt(
    path: str = "app/util.py",
    *,
    line_start: int = 1,
    lines: tuple[str, ...] = CODE,
    added: frozenset[int] | None = None,
) -> Excerpt:
    """Build an excerpt of commit a1b2c3d, with every line added unless `added` says otherwise."""
    every_line = frozenset(range(line_start, line_start + len(lines)))
    return Excerpt(path, "a1b2c3d", line_start, lines, every_line if added is None else added)


def make_context(*evidence: Excerpt, level: int = 1, suspected: bool = False) -> ExamContext:
    """Build the context of a level-`level` step on `evidence` (the sample excerpt by default)."""
    return ExamContext(
        skill="Python",
        level=level,
        title="Typed functions",
        objective="Write functions with full type annotations.",
        rubric=("Annotates every parameter", "Annotates the return type"),
        evidence=evidence or (make_excerpt(),),
        injection_suspected=suspected,
    )


def make_citation(line: int = 1, quote: str = "def add", path: str = "app/util.py") -> Citation:
    """Build a citation of a line of the sample excerpt."""
    return Citation(path=path, line=line, quote=quote)


def make_verdict(
    outcome: str = "pass", *, level: int = 1, citations: list[Citation] | None = None
) -> Verdict:
    """Build a verdict that cites the first line of the sample excerpt unless told otherwise."""
    return Verdict.model_validate(
        {
            "outcome": outcome,
            "demonstrated_level": level,
            "reasoning": "Both parameters and the return type are annotated.",
            "citations": [c.model_dump() for c in citations or [make_citation()]],
            "strengths": ["Full annotations"],
            "gaps": [],
            "next_micro_task": "Annotate the next function in app/util.py.",
        }
    )


def with_level(ctx: ExamContext, level: int) -> ExamContext:
    """Return `ctx` as a step of another level."""
    return replace(ctx, level=level)
