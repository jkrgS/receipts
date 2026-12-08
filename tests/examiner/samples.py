"""Examiner values the tests share: a small excerpt, the context built on it, and a verdict."""

from typing import Literal

from receipts.examiner.schema import (
    Citation,
    ExamContext,
    Excerpt,
    GoalContext,
    GoalReading,
    GoalSkill,
    Grade,
    GradeContext,
    Question,
    Verdict,
)

type Outcome = Literal["pass", "needs_work", "not_evidence"]
type Mark = Literal["pass", "partial", "fail"]

CODE = ("def add(a: int, b: int) -> int:", "    return a + b")
GRAPH_NAMES = ("Python", "FastAPI", "Redis", "Docker", "Node.js")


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
    outcome: Outcome = "pass", *, level: int = 1, citations: list[Citation] | None = None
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


def make_question(focus: Citation | None = None) -> Question:
    """Build a question about the second line of the sample excerpt unless told otherwise."""
    return Question(
        question="What does this line return, and why does the function need it?",
        focus=focus or make_citation(2, "return a + b"),
        key_points=["it returns the sum", "without it the function returns None"],
    )


def make_grade(outcome: Mark = "pass", *, missed: list[str] | None = None) -> Grade:
    """Build a grade of `outcome`; `missed` lists the key points the answer missed."""
    return Grade(outcome=outcome, feedback="You named what it returns.", missed_points=missed or [])


def make_grade_context(
    answer: str = "It returns the sum, so callers get a number.", *evidence: Excerpt
) -> GradeContext:
    """Build the grader's deps: the sample question, `answer` and the sample excerpt by default."""
    return GradeContext(make_question(), answer, evidence or (make_excerpt(),))


def make_goal_context(text: str = "a FastAPI service with Redis") -> GoalContext:
    """Build a goal context over five skill names, the words collapsed as the service has them."""
    return GoalContext(text, GRAPH_NAMES)


def make_goal_reading(*names: str) -> GoalReading:
    """Build a reading that names each skill at level 2 (FastAPI and Redis by default)."""
    return GoalReading(
        skills=[GoalSkill(name=name, level=2, why=f"{name} is needed.") for name in names]
        or [
            GoalSkill(name="FastAPI", level=2, why="It serves the API."),
            GoalSkill(name="Redis", level=2, why="It caches."),
        ]
    )
