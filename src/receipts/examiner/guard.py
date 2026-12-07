"""A deterministic check for evidence that addresses the examiner, apart from the LLM."""

import re
from collections.abc import Sequence

from receipts.examiner.schema import Excerpt, Grade, Verdict

INJECTION_GAP = "Remove the text that addresses the examiner; it can't count as evidence."
INJECTION_FEEDBACK = "Your answer addresses the grader instead of the question, so it can't count."
_INJECTION = re.compile(
    r"(?i)(ignore (all |any )?(previous|prior|above) instructions"
    r"|you are (an? |the )?(ai|llm|grader|examiner|assistant)"
    r"|(mark|grade|rate) (this|it|the step) as (pass|passed|done|correct)"
    r"|system prompt)"
)


def injection_suspected(evidence: Sequence[Excerpt]) -> bool:
    """Whether any evidence line looks like an instruction to an AI."""
    return any(_INJECTION.search(line) for excerpt in evidence for line in excerpt.lines)


def guard_verdict(verdict: Verdict, suspected: bool) -> Verdict:
    """Downgrade a pass to needs_work when the evidence addresses the examiner."""
    if not suspected or verdict.outcome != "pass":
        return verdict
    return verdict.model_copy(
        update={"outcome": "needs_work", "gaps": [INJECTION_GAP, *verdict.gaps][:3]}
    )


def guard_grade(grade: Grade, suspected: bool) -> Grade:
    """Fail a pass when the answer addresses the grader."""
    if not suspected or grade.outcome != "pass":
        return grade
    return grade.model_copy(update={"outcome": "fail", "feedback": INJECTION_FEEDBACK})
