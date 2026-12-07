"""Output for `verify`, `next` and `status`."""

from receipts.cli.render import console, pluralize
from receipts.cli.render.plans import (
    describe_step,
    print_next_line,
    print_progress_line,
    print_revision_panel,
)
from receipts.cli.render.receipts import print_hit_lines
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof, StepState, sessions
from receipts.domain.skills import SkillGraph
from receipts.errors import format_path
from receipts.service.planning import PathView
from receipts.service.progress import StatusView, describe_proof
from receipts.service.verifying import VerifyReport


def print_verify(report: VerifyReport, profile: Profile, graph: SkillGraph) -> None:
    """Show what a scan read, the receipts it issued, and where the learner stands."""
    root = format_path(report.repo.root)
    if report.view is None:
        console.print(f"No commits yet in {root}.")
        return
    scan = report.scan
    console.print(
        f"Scanned {pluralize(scan.scanned_commits, 'commit')} in {root}: "
        f"{pluralize(scan.new_hits, 'new hit')}."
    )
    for warning in scan.warnings:
        console.print(warning)
    print_revision_panel(report.view, graph)
    for issued in report.issued:
        receipt = issued.receipt
        sha = (receipt.commit_sha or "")[:7]
        console.print(f"Receipt: {describe_step(issued.step, graph)} · {receipt.proof} · {sha}")
        print_hit_lines(issued.hits)
    print_progress_line(report.view, profile)
    print_next_line(report.view)


def print_next(view: PathView, profile: Profile, graph: SkillGraph) -> None:
    """Show the step to do next with its task and proof, or that nothing is left."""
    print_revision_panel(view, graph)
    entry = view.progress.next
    if entry is None:
        console.print("Nothing left: every step is done or skipped.")
        return
    step, daily = entry.step, profile.daily_minutes
    position = 1 + [candidate.step.key for candidate in view.progress.steps].index(step.key)
    console.print(
        f"Next: {describe_step(step, graph)} · step {position} of {len(view.progress.steps)}"
    )
    console.print(step.template.objective)
    console.print(f"Task: {step.template.task}")
    console.print(f"Proof needed: {'; '.join(describe_proof(step))}")
    console.print(
        f"About {step.minutes} minutes: "
        f"{pluralize(sessions(step.minutes, daily), 'session')} at {daily} min a day."
    )


def print_status(status: StatusView, profile: Profile, graph: SkillGraph) -> None:
    """Show the proof counts, the proven levels, the time left and the ETA's movement."""
    view = status.view
    state = view.progress
    print_revision_panel(view, graph)
    console.print(
        f"Status for {profile.handle} → {view.path.goal.title} · revision {view.revision}",
        style="bold",
    )
    counts = " · ".join(f"{proof} {state.by_proof[proof]}" for proof in Proof)
    console.print(f"Proof: {counts}")
    skipped = sum(entry.state is StepState.SKIPPED for entry in state.steps)
    if skipped:
        console.print(f"Skipped: {skipped}")
    proven = ", ".join(
        f"{graph[skill_id].name} {level}" for skill_id, level in state.proven_levels.items()
    )
    console.print(f"Proven: {proven or 'none yet'}")
    print_progress_line(view, profile)
    if status.eta_change is not None:
        console.print(_describe_eta_change(status.eta_change))
    pending = sum(entry.exam_pending for entry in state.steps)
    if pending:
        console.print(f"Pending exams: {pending}")


def _describe_eta_change(days: int) -> str:
    """Say how far the ETA moved since the last status."""
    if days == 0:
        return "ETA unchanged since the last check."
    direction = "later" if days > 0 else "earlier"
    return f"ETA {pluralize(abs(days), 'day')} {direction} than at the last check."
