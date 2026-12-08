"""Output for profiles, their skills and goals, linked repositories and the goal list."""

from collections.abc import Sequence

from receipts.cli.render import console, make_table
from receipts.domain.catalog import Catalog
from receipts.domain.hits import SHORT_SHA
from receipts.domain.profile import LEVEL_NAMES, Goal, Profile, RepoLink
from receipts.domain.skills import Skill, SkillGraph
from receipts.errors import format_path
from receipts.service.own_goals import GoalDescribed


def print_linked(link: RepoLink) -> None:
    """Say which repository was linked, and from which commit its commits count."""
    root = format_path(link.root)
    if link.baseline_sha is None:
        console.print(f"Linked {root}; every commit counts.")
    else:
        console.print(f"Linked {root} from {link.baseline_sha[:SHORT_SHA]}.")


def print_created(profile: Profile, link: RepoLink | None) -> None:
    """Say that a profile was created, which repository was linked, and what to do next."""
    console.print(f"Created profile {profile.handle} and made it active.")
    if link is not None:
        print_linked(link)
    console.print(
        "Next: receipts profile skill set SKILL LEVEL for each skill you have, then receipts gap."
    )


def print_profile(profile: Profile, repos: Sequence[RepoLink], graph: SkillGraph) -> None:
    """Show a profile's heading, its skills and its linked repositories."""
    goal = f"goal: {profile.goal.title}" if profile.goal is not None else "no goal yet"
    console.print(
        f"{profile.handle} · {profile.experience_years:g} years · "
        f"{profile.daily_minutes} min a day · {goal}",
        style="bold",
    )
    table = make_table("Skill", "Level", "Years")
    for known in sorted(
        profile.skills.values(), key=lambda known: graph[known.skill_id].name.casefold()
    ):
        table.add_row(
            graph[known.skill_id].name,
            f"{known.level} {LEVEL_NAMES[known.level]}",
            f"{known.years:g}",
        )
    console.print(table)
    for link in repos:
        console.print(f"Linked: {format_path(link.root)}")


def print_profiles(profiles: Sequence[Profile], active: str | None) -> None:
    """List the profiles, marking the active one."""
    table = make_table("Handle", "Goal", "Skills")
    for profile in profiles:
        marker = "*" if profile.handle == active else " "
        title = profile.goal.title if profile.goal is not None else "none"
        table.add_row(f"{marker} {profile.handle}", title, str(len(profile.skills)))
    console.print(table)


def print_active(handle: str) -> None:
    """Say which profile is now active."""
    console.print(f"Active profile: {handle}.")


def print_skill_set(skill: Skill, level: int) -> None:
    """Say that a skill now has a level."""
    console.print(f"{skill.name} set to level {level} ({LEVEL_NAMES[level]}).")


def print_skill_removed(skill: Skill, handle: str) -> None:
    """Say that a skill left a profile."""
    console.print(f"Removed {skill.name} from {handle}'s skills.")


def print_goal_set(goal: Goal) -> None:
    """Say which goal a profile now has."""
    console.print(f"Goal set to {goal.title}.")


def print_goal_described(described: GoalDescribed, graph: SkillGraph) -> None:
    """Say how a goal in the learner's own words was read, and which skills it targets."""
    title = f'Goal set to "{described.goal.title}"'
    if described.failure is None:
        failed = (
            f", after {', '.join(described.failed_models)} failed"
            if described.failed_models
            else ""
        )
        console.print(f"{title}, read by {described.model}{failed}:")
    else:
        console.print(
            f"{title} from the skills it names, "
            f"because the examiner couldn't read it ({described.failure})."
        )
    table = make_table("Skill", "Target", "Why")
    for skill_id, level in described.goal.targets.items():
        why = described.reasons.get(skill_id, "named in your goal")
        table.add_row(graph[skill_id].name, f"{level} {LEVEL_NAMES[level]}", why)
    console.print(table)
    console.print("Next: receipts gap.")


def print_daily_set(minutes: int) -> None:
    """Say the new daily budget."""
    console.print(f"Daily budget set to {minutes} minutes.")


def print_goals(catalog: Catalog, graph: SkillGraph) -> None:
    """List the goal templates with their targets."""
    table = make_table("Key", "Kind", "Title", "Targets")
    for template in catalog.goals:
        targets = ", ".join(
            f"{graph[skill_id].name} {level}" for skill_id, level in template.targets.items()
        )
        table.add_row(template.key, template.kind.value, template.title, targets)
    console.print(table)
    console.print(
        'Or describe your own: receipts profile goal describe "a FastAPI service with Redis".'
    )
