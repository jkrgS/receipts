"""`link`: point a profile at a practice repository."""

from pathlib import Path
from typing import Annotated

import typer

from receipts.cli.context import command_session, get_options
from receipts.cli.render import profiles as render_profiles
from receipts.service import profiles

_HERE = Path()


def link_repo(
    ctx: typer.Context,
    path: Annotated[
        Path, typer.Argument(exists=True, file_okay=False, help="A folder inside the repository.")
    ] = _HERE,
    all_history: Annotated[
        bool,
        typer.Option(
            "--all-history", help="Count the commits that already exist, not only new ones."
        ),
    ] = False,
) -> None:
    """Link a practice repository; the current folder by default."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        render_profiles.print_linked(
            profiles.link_repo(session, profile, path, all_history=all_history)
        )
