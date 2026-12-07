"""`verify`, `next` and `status`: scan commits, and show where the learner stands."""

from pathlib import Path
from typing import Annotated

import typer

from receipts.cli.context import command_session, get_options
from receipts.cli.render import hooks as render_hooks
from receipts.cli.render import progress as render_progress
from receipts.service import exam_records, planning, profiles, progress, verifying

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
    hook: Annotated[
        bool,
        typer.Option("--hook", help="What the post-commit hook runs: terse, and it never fails."),
    ] = False,
    no_exam: Annotated[
        bool, typer.Option("--no-exam", help="Skip the exam this time and leave it pending.")
    ] = False,
) -> None:
    """Scan new commits, issue a receipt for each step they prove, and show the result."""
    with command_session(ctx, hook=hook) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        link = verifying.find_repo(session, profile, repo)
        report = verifying.verify(session, profile, link, exam=not no_exam, background=hook)
        if hook:
            render_hooks.print_hook_report(report, session.graph)
        else:
            render_progress.print_verify(report, profile, session.graph)


def show_next(ctx: typer.Context) -> None:
    """Show the next step: its task, the proof it needs, and how long it takes."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        view = planning.refresh_path(session, profile)
        micro_task = exam_records.find_last_micro_task(session, profile, view)
        render_progress.print_next(view, profile, session.graph, micro_task)


def show_status(ctx: typer.Context) -> None:
    """Show progress by proof, the proven levels, the ETA and the exams still pending."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        render_progress.print_status(progress.show_status(session, profile), profile, session.graph)
