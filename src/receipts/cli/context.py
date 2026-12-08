"""What every command shares: the global options, and the session with its error handling."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Annotated

import typer

from receipts.cli import render
from receipts.errors import ReceiptsError
from receipts.service.session import Session, open_session
from receipts.settings import Settings

HERE = Path()

# A plain alias, not a `type` statement: Typer reads an option's settings only through `Annotated`.
RepoOption = Annotated[
    Path,
    typer.Option(
        "--repo",
        exists=True,
        file_okay=False,
        help="A folder inside a linked repository; default: the current folder.",
    ),
]


@dataclass(frozen=True, slots=True)
class Options:
    """The global options, kept in `ctx.obj` by the callback."""

    handle: str | None
    home: Path | None
    debug: bool


def get_options(ctx: typer.Context) -> Options:
    """Return the global options of the running command."""
    options: Options = ctx.obj
    return options


@contextmanager
def handle_errors(ctx: typer.Context, *, hook: bool = False) -> Iterator[None]:
    """Turn a command's failures into a message and an exit code, without opening a session."""
    try:
        yield
    except (typer.Exit, typer.Abort, typer.TyperException):
        raise
    except Exception as error:
        if get_options(ctx).debug:
            raise
        if isinstance(error, ReceiptsError):
            message, hint = error.message, error.hint
        else:
            message = f"unexpected failure ({type(error).__name__})."
            hint = "Run the command again with --debug to see the traceback."
        if hook:
            render.print_hook_error(message)
        else:
            render.print_error(message, hint)
        raise typer.Exit(0 if hook else 1) from None


@contextmanager
def command_session(ctx: typer.Context, *, hook: bool = False) -> Iterator[Session]:
    """Open a session for one command, and turn its failures into a message and an exit code."""
    options = get_options(ctx)
    env = (
        {**os.environ, "RECEIPTS_HOME": str(options.home)}
        if options.home is not None
        else os.environ
    )
    with (
        handle_errors(ctx, hook=hook),
        open_session(Settings.from_env(env), date.today()) as session,
    ):
        yield session
