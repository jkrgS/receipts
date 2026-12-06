"""The command line: Typer commands that call `service` and print through `render`."""

from typing import Annotated

import typer

from receipts import __version__
from receipts.cli import render

app = typer.Typer(
    name="receipts",
    help="A learning path that checks its own homework.",
    no_args_is_help=True,
    add_completion=False,
)


def _show_version(requested: bool) -> None:
    if requested:
        render.print_version(__version__)
        raise typer.Exit


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option("--version", callback=_show_version, is_eager=True, help="Show the version."),
    ] = False,
) -> None:
    """Global options for every command."""
