"""`path`: the learning path, replanned when its inputs have changed."""

from typing import Annotated

import typer

from receipts.cli.context import command_session, get_options
from receipts.cli.render import plans as render_plans
from receipts.service import planning, profiles


def show_path(
    ctx: typer.Context,
    replan: Annotated[
        bool, typer.Option("--replan", help="Save a new revision even if nothing changed.")
    ] = False,
) -> None:
    """Show the learning path; a changed input replans it first and prints what changed."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        view = planning.refresh_path(session, profile, force=replan)
        render_plans.print_path(view, profile, session.graph)
