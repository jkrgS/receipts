"""Output for the gap and the path."""

from rich import box
from rich.console import Group
from rich.panel import Panel
from rich.text import Text

from receipts.cli.render import console, make_table, pluralize
from receipts.domain.catalog import Requirement
from receipts.domain.gap import Gap, GapItem, Reason, Transfer
from receipts.domain.path import Step
from receipts.domain.profile import Profile
from receipts.domain.progress import PathDiff, StepState
from receipts.domain.skills import SkillGraph
from receipts.service.planning import PathView

_SHOWN_STATES = frozenset({StepState.NEXT, StepState.DONE, StepState.SKIPPED})
# Escaped: ruff's RUF001 flags these two as look-alikes of - and x.
_MINUS = "\u2212"
_TIMES = "\u00d7"


def print_gap(gap: Gap, handle: str, graph: SkillGraph) -> None:
    """Show what a profile still has to learn for its goal, and what transfers from its skills."""
    console.print(f"Gap for {handle} → {gap.goal.title}", style="bold")
    if not gap.items:
        console.print(f"Nothing to learn: {handle} already covers {gap.goal.title}.")
    else:
        table = make_table("Skill", "Now", "Target", "Why", "Transfer")
        for item in gap.items:
            table.add_row(
                graph[item.skill_id].name,
                str(item.current),
                str(item.target),
                _describe_reason(item, graph),
                _describe_transfer(item.transfer, graph),
            )
        console.print(table)
    for item in gap.items:
        if item.transfer is not None:
            source, target = graph[item.transfer.from_skill].name, graph[item.skill_id].name
            console.print(f"{source} → {target}: {item.transfer.note}")
    for label, skill_ids in (("Covered", gap.covered), ("Removed", gap.removed)):
        if skill_ids:
            console.print(f"{label}: {', '.join(graph[skill_id].name for skill_id in skill_ids)}")
    for warning in gap.warnings:
        console.print(warning)


def print_path(view: PathView, profile: Profile, graph: SkillGraph) -> None:
    """Show a path with its steps and states, the time left, and the next step."""
    print_revision_panel(view, graph)
    goal = view.path.goal
    console.print(
        f"Path for {profile.handle} → {goal.title} · revision {view.revision}", style="bold"
    )
    table = make_table("#", "Step", "Skill", "Minutes", "Proof", "State")
    for position, entry in enumerate(view.progress.steps, start=1):
        step = entry.step
        table.add_row(
            str(position),
            step.template.title,
            _describe_skill(step, graph),
            _describe_minutes(step),
            ", ".join(_describe_requirement(requirement) for requirement in step.template.proof),
            entry.state.value if entry.state in _SHOWN_STATES else "",
        )
    console.print(table)
    print_progress_line(view, profile)
    print_next_line(view)


def print_revision_panel(view: PathView, graph: SkillGraph) -> None:
    """Show why a new revision was saved and what it changed; nothing when none was."""
    if view.diff is not None:
        console.print(_make_diff_panel(view, view.diff, graph))


def print_progress_line(view: PathView, profile: Profile) -> None:
    """Show the minutes to go, the sessions and the ETA, or that the path is done."""
    state = view.progress
    if state.eta is None:
        console.print("Done.")
        return
    console.print(
        f"{state.remaining_minutes} of {view.path.total_minutes} minutes to go · "
        f"{pluralize(view.sessions, 'session')} at {profile.daily_minutes} min a day · "
        f"ETA {state.eta.isoformat()}"
    )


def print_next_line(view: PathView) -> None:
    """Show the step to do next and its task; nothing when no step is left."""
    if view.progress.next is not None:
        template = view.progress.next.step.template
        console.print(f"Next: {template.title}. {template.task}")


def _describe_reason(item: GapItem, graph: SkillGraph) -> str:
    """Return why a skill is in the gap."""
    if item.reason is Reason.PREREQUISITE:
        return f"needed by {', '.join(graph[skill_id].name for skill_id in item.required_by)}"
    return item.reason.value


def _describe_transfer(transfer: Transfer | None, graph: SkillGraph) -> str:
    """Return the skill that shortens learning, with its level and discount, or an empty cell."""
    if transfer is None:
        return ""
    return (
        f"{graph[transfer.from_skill].name} L{transfer.from_level} {_describe_discount(transfer)}"
    )


def _describe_discount(transfer: Transfer) -> str:
    """Return a transfer's discount as a rounded percentage."""
    return f"{_MINUS}{round(transfer.discount * 100)}%"


def _describe_minutes(step: Step) -> str:
    """Return a step's minutes, with the discount that its transfer gave."""
    if step.transfer is None:
        return str(step.minutes)
    return f"{step.minutes} ({_describe_discount(step.transfer)})"


def describe_step(step: Step, graph: SkillGraph) -> str:
    """Return a step's title with its skill and level, as `Typed functions (Python 1)`."""
    return f"{step.template.title} ({_describe_skill(step, graph)})"


def _describe_skill(step: Step, graph: SkillGraph) -> str:
    """Return a step's skill and level, as `Python 1`."""
    return f"{graph[step.template.skill_id].name} {step.template.level}"


def _describe_requirement(requirement: Requirement) -> str:
    """Return a detector id, with how many hits it needs when that is more than one."""
    if requirement.min_hits > 1:
        return f"{requirement.detector} {_TIMES}{requirement.min_hits}"
    return requirement.detector


def _make_diff_panel(view: PathView, diff: PathDiff, graph: SkillGraph) -> Panel:
    """Return the panel that says why a revision was saved and what it changed."""
    steps = {step.key: step for step in view.path.steps}
    lines = [f"Revision {view.revision}: {view.reason}", _count_changes(diff)]
    for key in diff.added:
        lines.append(f"+ {describe_step(steps[key], graph)}")
    lines.extend(f"- {key}" for key in diff.removed)
    return Panel(Group(*(Text(line) for line in lines)), box=box.SIMPLE)


def _count_changes(diff: PathDiff) -> str:
    """Return how many steps a revision added, removed, kept and carried over."""
    return (
        f"{len(diff.added)} added · {len(diff.removed)} removed · "
        f"{len(diff.kept)} kept · {len(diff.carried)} carried over"
    )
