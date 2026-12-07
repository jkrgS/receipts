"""`exam`: judge one receipt, or every receipt whose exam is still pending."""

from typing import Annotated

import typer

from receipts.cli.context import command_session, get_options
from receipts.cli.render import exams as render_exams
from receipts.errors import ReceiptsError
from receipts.service import defending, examining, profiles


def exam_receipts(
    ctx: typer.Context,
    step: Annotated[
        str | None,
        typer.Argument(help="A step's number, its key, or the start of its key."),
    ] = None,
    pending: Annotated[
        bool, typer.Option("--pending", help="Examine every receipt whose exam is pending.")
    ] = False,
    quiet: Annotated[
        bool, typer.Option("--quiet", help="Print nothing; for the background run.")
    ] = False,
) -> None:
    """Examine one receipt, or retry every pending exam, and show the verdicts."""
    with command_session(ctx) as session:
        if step is None and not pending:
            raise ReceiptsError(
                "Name a step, or pass --pending.", "receipts exam 3, or receipts exam --pending."
            )
        if step is not None and pending:
            raise ReceiptsError("Give a step or --pending, not both.")
        with examining.hold_exam_lock(session.settings):
            profile = profiles.load_profile(session, get_options(ctx).handle)
            if step is None:
                view, results = examining.examine_pending(session, profile)
                graded = defending.grade_pending_defenses(session, profile)
            else:
                view, result = examining.examine_step(session, profile, step)
                results, graded = (result,), ()
        if not quiet:
            render_exams.print_exams(view, results, graded, session.graph)
