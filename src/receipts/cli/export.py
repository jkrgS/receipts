"""`export`: write the proof portfolio, to the screen or to a file."""

from pathlib import Path
from typing import Annotated

import typer

from receipts.cli.context import command_session, get_options
from receipts.cli.render import exports as render_exports
from receipts.service import exporting, profiles


def export_receipts(
    ctx: typer.Context,
    out: Annotated[
        Path | None,
        typer.Option(
            "--out", dir_okay=False, help="Write the portfolio to this file instead of the screen."
        ),
    ] = None,
) -> None:
    """Export your proof portfolio as Markdown: your receipts, with links and no code."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        text = exporting.export_portfolio(session, profile, out)
        if out is None:
            render_exports.print_portfolio(text)
        else:
            render_exports.print_written(out)
