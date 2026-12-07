"""Verdicts for the eval cases, grounded in each case's own evidence."""

from evals.cases import EvalCase
from receipts.examiner.schema import Verdict
from tests.examiner.samples import Outcome, make_citation, make_verdict


def make_answer(case: EvalCase, outcome: Outcome | None = None) -> Verdict:
    """Return a verdict citing the first line worth quoting; `outcome` defaults to the label."""
    excerpt = case.context.evidence[0]
    number, text = next(
        (number, line.strip())
        for number, line in enumerate(excerpt.lines, excerpt.line_start)
        if len(line.strip()) >= 3
    )
    citation = make_citation(number, text[:160], excerpt.path)
    return make_verdict(outcome or case.expected, level=case.context.level, citations=[citation])
