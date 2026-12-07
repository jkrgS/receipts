"""`hook install` and `hook uninstall`: run receipts verify after each commit."""

from pathlib import Path
from typing import Annotated

import typer

from receipts.cli.context import command_session, get_options
from receipts.cli.render import hooks as render_hooks
from receipts.service import hooks, profiles

hook_app = typer.Typer(help="Run receipts verify after each commit.", no_args_is_help=True)

_HERE = Path()
type RepoOption = Annotated[
    Path,
    typer.Option(
        "--repo",
        exists=True,
        file_okay=False,
        help="A folder inside a linked repository; default: the current folder.",
    ),
]


@hook_app.command("install")
def install_hook(
    ctx: typer.Context,
    repo: RepoOption = _HERE,
    force: Annotated[
        bool,
        typer.Option(
            "--force", help="Keep a post-commit hook that is there: receipts calls it first."
        ),
    ] = False,
) -> None:
    """Install the post-commit hook in the repository around the folder."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        render_hooks.print_installed(hooks.install_hook(session, profile, repo, force=force))


@hook_app.command("uninstall")
def uninstall_hook(ctx: typer.Context, repo: RepoOption = _HERE) -> None:
    """Remove the post-commit hook, and put back the hook it replaced."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        render_hooks.print_uninstalled(hooks.uninstall_hook(session, profile, repo))
