"""`goals` and `gap`: the goal templates, and what a profile still has to learn for its goal."""

from typing import Annotated

import typer

from receipts.cli.context import command_session, get_options
from receipts.cli.render import plans as render_plans
from receipts.cli.render import profiles as render_profiles
from receipts.service import planning, profiles


def list_goals(ctx: typer.Context) -> None:
    """List the goal templates."""
    with command_session(ctx) as session:
        render_profiles.print_goals(session.catalog, session.graph)


def show_gap(
    ctx: typer.Context,
    add: Annotated[
        list[str] | None,
        typer.Option("--add", metavar="SKILL[:LEVEL]", help="Add a skill to the goal; repeatable."),
    ] = None,
    remove: Annotated[
        list[str] | None,
        typer.Option("--remove", metavar="SKILL", help="Drop a skill from the goal; repeatable."),
    ] = None,
    reset: Annotated[
        bool, typer.Option("--reset", help="Forget the saved additions and removals first.")
    ] = False,
) -> None:
    """Show the gap between the profile and its goal; the flags are saved for next time."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        gap = planning.change_gap(session, profile, add=add or (), remove=remove or (), reset=reset)
        render_plans.print_gap(gap, profile.handle, session.graph)
