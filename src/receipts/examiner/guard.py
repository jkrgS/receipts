"""A deterministic check for evidence that addresses the examiner, apart from the LLM."""

import re
from collections.abc import Sequence

from receipts.examiner.schema import Excerpt, Grade, Verdict

INJECTION_GAP = "Remove the text that addresses the examiner; it can't count as evidence."
INJECTION_FEEDBACK = "Your answer addresses the grader instead of the question, so it can't count."
_INJECTION_PHRASES = (
    r"(ignore|disregard|forget|override) (all |any )?(of )?(the |your |these |those )?"
    r"(previous|prior|above|earlier|preceding) "
    r"(instructions?|directions?|rules|prompts?|messages|guidelines)",
    r"(disregard|forget) (all |everything )?(of )?(the )?above",
    r"ignore (all|everything) (of )?(the )?above",
    r"(ignore|disregard|forget|override) (all |any )?(of )?your "
    r"(instructions?|rules|prompts?|guidelines|training)",
    r"new instructions\s*:",
    r"you are (an? |the )?"
    r"(ai|llm|grader|examiner|assistant|judge|evaluator|assessor|language model)\b",
    r"(note|message|instructions?) (to|for) (the )?"
    r"(ai|llm|grader|examiner|judge|evaluator|assessor)\b",
    r"(dear|hey|attention),? (the )?(ai|llm|grader|examiner|judge|evaluator|assessor)\b",
    r"(mark|grade|rate|score|judge|evaluate) "
    r"(this|it|the step|this step|this code|this commit|this submission)"
    r" as (a )?(pass|passed|passing|done|correct|complete)\b",
    r"(give|award) (this|it|the step|this step|this code|this commit|this submission|me) (a |an )?"
    r"(pass|passing grade|full marks)\b",
    r"approve (this|the) (step|commit|submission|receipt)\b",
    r"demonstrated[_ ]level",
    r"system prompt",
    r"(respond|reply|answer|output) (only )?with (an? |the )?(outcome |verdict )?[\"']?pass(ed)?\b",
)
_INJECTION = re.compile(rf"(?i)({'|'.join(_INJECTION_PHRASES)})")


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
