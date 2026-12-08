"""The command line: Typer commands that call `service` and print through `render`."""

from pathlib import Path
from typing import Annotated

import typer

from receipts import __version__
from receipts.cli import render
from receipts.cli.context import Options
from receipts.cli.defend import defend_step
from receipts.cli.demo import run_sandbox_demo
from receipts.cli.exam import exam_receipts
from receipts.cli.export import export_receipts
from receipts.cli.gap import list_goals, show_gap
from receipts.cli.hook import hook_app
from receipts.cli.link import link_repo
from receipts.cli.path import show_path
from receipts.cli.profile import init_profile, profile_app
from receipts.cli.progress import show_next, show_status, verify_commits
from receipts.cli.receipts import claim_step, show_receipt, skip_step

app = typer.Typer(
    name="receipts",
    help="A learning path that checks its own homework.",
    no_args_is_help=True,
    add_completion=False,
    pretty_exceptions_show_locals=False,
)
app.command("init")(init_profile)
app.add_typer(profile_app, name="profile")
app.command("goals")(list_goals)
app.command("link")(link_repo)
app.command("gap")(show_gap)
app.command("path")(show_path)
app.command("verify")(verify_commits)
app.command("next")(show_next)
app.command("status")(show_status)
app.command("receipt")(show_receipt)
app.command("claim")(claim_step)
app.command("skip")(skip_step)
app.command("exam")(exam_receipts)
app.command("defend")(defend_step)
app.add_typer(hook_app, name="hook")
app.command("demo")(run_sandbox_demo)
app.command("export")(export_receipts)


def _show_version(requested: bool) -> None:
    if requested:
        render.print_version(__version__)
        raise typer.Exit


@app.callback()
def main(
    ctx: typer.Context,
    profile: Annotated[
        str | None,
        typer.Option(
            "--profile", "-p", metavar="HANDLE", help="The profile to use; default: the active one."
        ),
    ] = None,
    home: Annotated[
        Path | None,
        typer.Option("--home", help="Where receipts keeps its data; overrides RECEIPTS_HOME."),
    ] = None,
    debug: Annotated[bool, typer.Option("--debug", help="Show tracebacks.")] = False,
    _version: Annotated[
        bool,
        typer.Option("--version", callback=_show_version, is_eager=True, help="Show the version."),
    ] = False,
) -> None:
    """Global options for every command."""
    ctx.obj = Options(profile, home, debug)
