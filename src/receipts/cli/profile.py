"""`init` and the `profile` commands: create, show, list and switch profiles, edit one."""

from pathlib import Path
from typing import Annotated

import typer

from receipts.cli.context import command_session, get_options
from receipts.cli.render import profiles as render_profiles
from receipts.service import own_goals, profiles

profile_app = typer.Typer(help="Show, list and edit profiles.", no_args_is_help=True)
skill_app = typer.Typer(help="Edit the skills of the profile.", no_args_is_help=True)
goal_app = typer.Typer(help="Set the goal of the profile.", no_args_is_help=True)
profile_app.add_typer(skill_app, name="skill")
profile_app.add_typer(goal_app, name="goal")

_SKILL = typer.Argument(help="A skill name, slug, id or alias.")


def init_profile(
    ctx: typer.Context,
    handle: Annotated[str, typer.Option(prompt=True, help="The new profile's handle.")],
    goal: Annotated[
        str | None, typer.Option(help="A goal key, a title, stack:SKILL, or a skill name.")
    ] = None,
    daily_minutes: Annotated[
        int, typer.Option(min=1, max=1440, help="Minutes you can learn each day.")
    ] = 30,
    years: Annotated[float, typer.Option(min=0, help="Years of professional experience.")] = 0,
) -> None:
    """Create a profile, make it active, and link the current repository if there is one."""
    with command_session(ctx) as session:
        profile, link = profiles.create_profile(
            session,
            handle,
            years=years,
            daily_minutes=daily_minutes,
            goal_text=goal,
            here=Path.cwd(),
        )
        render_profiles.print_created(profile, link)


@profile_app.command("show")
def show_profile(ctx: typer.Context) -> None:
    """Show the profile, its skills and its linked repositories."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        repos = profiles.list_repos(session, profile)
        render_profiles.print_profile(profile, repos, session.graph)


@profile_app.command("list")
def list_profiles(ctx: typer.Context) -> None:
    """List every profile and mark the active one."""
    with command_session(ctx) as session:
        render_profiles.print_profiles(*profiles.list_profiles(session))


@profile_app.command("use")
def use_profile(
    ctx: typer.Context, handle: Annotated[str, typer.Argument(help="The profile to switch to.")]
) -> None:
    """Make another profile the active one."""
    with command_session(ctx) as session:
        profiles.use_profile(session, handle)
        render_profiles.print_active(handle)


@skill_app.command("set")
def set_skill(
    ctx: typer.Context,
    skill: Annotated[str, _SKILL],
    level: Annotated[int, typer.Argument(min=1, max=5, help="1 Basics to 5 Expert.")],
    years: Annotated[float, typer.Option(min=0, help="Years you have used the skill.")] = 0,
) -> None:
    """Set the level and years of a skill."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        known = profiles.set_skill(session, profile, skill, level, years)
        render_profiles.print_skill_set(known, level)


@skill_app.command("rm")
def remove_skill(ctx: typer.Context, skill: Annotated[str, _SKILL]) -> None:
    """Remove a skill from the profile."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        removed = profiles.remove_skill(session, profile, skill)
        render_profiles.print_skill_removed(removed, profile.handle)


@goal_app.command("set")
def set_goal(
    ctx: typer.Context,
    goal: Annotated[str, typer.Argument(help="A goal key, a title, stack:SKILL, or a skill name.")],
) -> None:
    """Set the goal; `receipts goals` lists the templates."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        render_profiles.print_goal_set(profiles.set_goal(session, profile, goal))


@goal_app.command("describe")
def describe_goal(
    ctx: typer.Context,
    text: Annotated[str, typer.Argument(help="Your goal, in your own words.")],
) -> None:
    """Set a goal in your own words; the examiner reads it onto the graph's skills."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        described = own_goals.describe_goal(session, profile, text)
        render_profiles.print_goal_described(described, session.graph)


@profile_app.command("daily")
def set_daily_minutes(
    ctx: typer.Context,
    minutes: Annotated[int, typer.Argument(min=1, max=1440, help="Minutes to learn each day.")],
) -> None:
    """Set the daily time budget."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        profiles.set_daily_minutes(session, profile, minutes)
        render_profiles.print_daily_set(minutes)
