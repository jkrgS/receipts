"""`receipt`, `claim` and `skip`: show a step's proof, or mark a step done without evidence."""

from typing import Annotated

import typer

from receipts.cli.context import command_session, get_options
from receipts.cli.render import receipts as render_receipts
from receipts.service import profiles, receipts

_STEP = typer.Argument(help="A step's number, its key, or the start of its key.")


def show_receipt(ctx: typer.Context, step: Annotated[str, _STEP]) -> None:
    """Show a step's receipt: its proof, its hits with their code and links."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        detail = receipts.show_receipt(session, profile, step)
        render_receipts.print_receipt(detail, session.graph)


def claim_step(ctx: typer.Context, step: Annotated[str, _STEP]) -> None:
    """Mark a step done without evidence; verify can back it up later."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        change = receipts.claim_step(session, profile, step)
        render_receipts.print_claimed(change, session.graph)


def skip_step(
    ctx: typer.Context,
    step: Annotated[str, _STEP],
    reason: Annotated[str, typer.Option("--reason", help="Why the step needs no work.")],
) -> None:
    """Skip a step you already know, and say why."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        change = receipts.skip_step(session, profile, step, reason)
        render_receipts.print_skipped(change, session.graph)
