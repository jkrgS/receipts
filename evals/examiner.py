"""Run the eval cases through the examiner and print how it did: `python -m evals.examiner`."""

import os
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from pydantic_ai import Agent

from evals.cases import EvalCase, load_cases
from receipts.examiner.agents import build_examiner
from receipts.examiner.failures import describe_offline
from receipts.examiner.guard import guard_verdict
from receipts.examiner.prompts import render_exam_prompt
from receipts.examiner.schema import ExamContext, Verdict
from receipts.examiner.service import build_configured_agent, run_agent
from receipts.settings import Settings

CASES_DIR = Path(__file__).parent / "cases"
FAILED = "failed: "

type MakeAgent = Callable[[], Agent[ExamContext, Verdict]]


@dataclass(frozen=True, slots=True)
class CaseResult:
    """What the examiner gave for one case; `outcome` reads `failed: …` when it gave no verdict."""

    name: str
    expected: str
    outcome: str
    right: bool
    model: str | None  # the model that answered; None for a failure
    retries: int
    seconds: float
    unguarded: str | None = None  # the verdict's own outcome, when the guard changed it


def _run_case(case: EvalCase, settings: Settings, make_agent: MakeAgent) -> CaseResult:
    started = time.perf_counter()
    answer = run_agent(make_agent, render_exam_prompt(case.context), case.context, settings)
    seconds = time.perf_counter() - started
    if answer.output is None:
        outcome = f"{FAILED}{answer.failure}"
        return CaseResult(case.name, case.expected, outcome, False, None, 0, seconds)
    verdict = answer.output
    outcome = guard_verdict(verdict, case.context.injection_suspected).outcome
    return CaseResult(
        case.name,
        case.expected,
        outcome,
        outcome == case.expected,
        answer.model,
        answer.requests - 1,
        seconds,
        unguarded=verdict.outcome if verdict.outcome != outcome else None,
    )


def run_cases(
    cases: Sequence[EvalCase], settings: Settings, *, make_agent: MakeAgent | None = None
) -> list[CaseResult]:
    """Run each case through the examiner, on the configured models unless `make_agent` is given."""

    def build_configured() -> Agent[ExamContext, Verdict]:
        return build_configured_agent(settings, build_examiner)

    return [_run_case(case, settings, make_agent or build_configured) for case in cases]


def _note_guard(result: CaseResult) -> str:
    return "" if result.unguarded is None else f" (guard: {result.unguarded})"


def render_table(results: Sequence[CaseResult]) -> str:
    """Render the results as a Markdown table, then the accuracy line."""
    rows = [
        f"| {r.name} | {r.expected} | {r.outcome}{_note_guard(r)} | {'✓' if r.right else '✗'} "
        f"| {r.model or '-'} | {r.retries} | {r.seconds:.1f} |"
        for r in results
    ]
    header = [
        "| Case | Expected | Outcome | Right | Model | Retries | Seconds |",
        "|---|---|---|---|---|---|---|",
    ]
    accuracy = f"Accuracy: {sum(r.right for r in results)} of {len(results)}"
    return "\n".join([*header, *rows, "", accuracy])


def main(env: Mapping[str, str] = os.environ) -> int:
    """Print a run's table; exit 1 when the examiner is offline or a case could not run."""
    settings = Settings.from_env(env)
    if (variable := settings.find_missing_key(env)) is not None:
        print(describe_offline(variable))
        return 1
    fallback = f", falling back to {settings.fallback_model}" if settings.fallback_model else ""
    print(f"Models: {settings.model}{fallback}\n")
    results = run_cases(load_cases(CASES_DIR), settings)
    print(render_table(results))
    return int(any(result.outcome.startswith(FAILED) for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
