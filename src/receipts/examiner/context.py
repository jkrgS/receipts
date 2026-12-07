"""Building the agents' deps from a step's template and its evidence."""

from collections.abc import Sequence

from receipts.domain.catalog import StepTemplate
from receipts.examiner.guard import injection_suspected
from receipts.examiner.schema import ExamContext, Excerpt


def make_context(skill: str, template: StepTemplate, evidence: Sequence[Excerpt]) -> ExamContext:
    """Return the deps for examining `template` of `skill` on `evidence`."""
    return ExamContext(
        skill=skill,
        level=template.level,
        title=template.title,
        objective=template.objective,
        rubric=template.rubric,
        evidence=tuple(evidence),
        injection_suspected=injection_suspected(evidence),
    )
