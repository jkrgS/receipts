"""`demo`: replay Maya's week in a sandbox, apart from your own data."""

from pathlib import Path
from typing import Annotated

import typer

from receipts.cli.context import handle_errors
from receipts.cli.render import demo as render_demo
from receipts.service import demo


def run_sandbox_demo(
    ctx: typer.Context,
    folder: Annotated[
        Path | None,
        typer.Option(
            "--dir",
            file_okay=False,
            help="Run in this new or empty folder; default: a new temporary one.",
        ),
    ] = None,
    pause: Annotated[
        bool, typer.Option("--pause", help="Wait for Enter before each step.")
    ] = False,
    no_llm: Annotated[
        bool,
        typer.Option("--no-llm", help="Skip the steps that need the model, and turn exams off."),
    ] = False,
) -> None:
    """Replay Maya's week in a sandbox, in a home and a repository of its own."""
    with handle_errors(ctx):
        sandbox = demo.run_demo(
            demo.load_demo_script(),
            folder,
            no_llm=no_llm,
            show=render_demo.print_line,
            wait=render_demo.wait_for_enter if pause else lambda: None,
        )
        render_demo.print_done(sandbox)
