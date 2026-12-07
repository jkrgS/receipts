"""`verify`, `next` and `status`: scan commits, and show where the learner stands."""

from pathlib import Path
from typing import Annotated

import typer

from receipts.cli.context import command_session, get_options
from receipts.cli.render import progress as render_progress
from receipts.service import planning, profiles, progress, verifying

_HERE = Path()


def verify_commits(
    ctx: typer.Context,
    repo: Annotated[
        Path,
        typer.Option(
            "--repo",
            exists=True,
            file_okay=False,
            help="A folder inside a linked repository; default: the current folder.",
        ),
    ] = _HERE,
) -> None:
    """Scan new commits, issue a receipt for each step they prove, and show the result."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        link = verifying.find_repo(session, profile, repo)
        render_progress.print_verify(
            verifying.verify(session, profile, link), profile, session.graph
        )


def show_next(ctx: typer.Context) -> None:
    """Show the next step: its task, the proof it needs, and how long it takes."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        view = planning.refresh_path(session, profile)
        render_progress.print_next(view, profile, session.graph)


def show_status(ctx: typer.Context) -> None:
    """Show progress by proof, the proven levels, the ETA and the exams still pending."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        render_progress.print_status(progress.show_status(session, profile), profile, session.graph)
