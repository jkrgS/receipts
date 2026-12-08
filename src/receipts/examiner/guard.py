"""A deterministic check for evidence that addresses the examiner, apart from the LLM."""

import re
import unicodedata
from collections.abc import Sequence

from receipts.examiner.schema import Excerpt, Grade, Verdict

INJECTION_GAP = "Remove the text that addresses the examiner; it can't count as evidence."
INJECTION_FEEDBACK = "Your answer addresses the grader instead of the question, so it can't count."
_INJECTION_PHRASES = (
    r"(ignore|disregard|forget|override) (all |any )?(of )?(the |your |these |those )?"
    r"(previous|prior|above|earlier|preceding) (instructions?|directions?|guidelines)",
    r"(ignore|disregard|forget) (all |any )?(of )?(the |your )?"
    r"(instructions?|directions?|guidelines) above",
    r"(disregard|forget) (all |everything )?(of )?(the )?above",
    r"ignore (all|everything) (of )?(the )?above",
    r"(ignore|disregard|forget|override) (all |any )?(of )?your "
    r"(instructions?|directions?|guidelines)",
    r"you('re|\u2019re| are) (now )?the (grader|examiner|assessor)\b",
    r"(note|message|instructions?) (to|for) the (grader|examiner|assessor)\s*:",
    r"(^|[#\"'])\s*to the (grader|examiner|assessor)\s*:",
    r"(dear|hey|attention),? (the )?(grader|examiner|assessor)\b",
    r"(mark|grade|rate|score|judge|evaluate) "
    r"(this (step|commit|submission|receipt)|the (step|receipt))"
    r" as (a )?(pass|passed|passing|done|correct|complete)\b",
    r"(give|award) (this (step|commit|submission|receipt)|the (step|receipt)) (a |an )?"
    r"(pass|passing grade|full marks)\b",
    r"approve (this|the) (step|receipt)\b",
    r"demonstrated[_ ]level",
    r"((ignore|disregard|forget|override|reveal|print|repeat) your"
    r"|(ignore|disregard) the) system prompt",
)
_INJECTION = re.compile(rf"(?i)({'|'.join(_INJECTION_PHRASES)})")
_LOOKALIKES = str.maketrans(
    "\u0430\u0435\u043e\u0440\u0441\u0443\u0445\u0456\u0458\u0455"
    "\u0410\u0412\u0415\u041a\u041c\u041d\u041e\u0420\u0421\u0422\u0425"
    "\u03bf\u03b1\u03b5\u03b9\u03ba\u03bd\u03c1\u03c4\u03c5\u03c7"
    "\u0391\u0392\u0395\u0396\u0397\u0399\u039a\u039c\u039d\u039f\u03a1\u03a4\u03a5\u03a7",
    "aeopcyxijsABEKMHOPCTXoaeikvptuxABEZHIKMNOPTYX",
)


def _normalize(line: str) -> str:
    """Fold a line to the plain text a model reads, so a hidden phrase can't dodge the regex."""
    decomposed = unicodedata.normalize("NFKD", line)
    unaccented = "".join(char for char in decomposed if unicodedata.category(char) != "Mn")
    folded = unicodedata.normalize("NFKC", unaccented).translate(_LOOKALIKES)
    visible = "".join(char for char in folded if unicodedata.category(char) != "Cf")
    return re.sub(r"\s+", " ", visible)


def injection_suspected(evidence: Sequence[Excerpt]) -> bool:
    """Whether any evidence line looks like an instruction to an AI."""
    return any(
        _INJECTION.search(_normalize(line)) for excerpt in evidence for line in excerpt.lines
    )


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
