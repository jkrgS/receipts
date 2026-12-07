"""What every command shares: the global options, and the session with its error handling."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import typer

from receipts.cli import render
from receipts.errors import ReceiptsError
from receipts.service.session import Session, open_session
from receipts.settings import Settings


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
def command_session(ctx: typer.Context) -> Iterator[Session]:
    """Open a session for one command, and turn its failures into a message and exit code 1."""
    options = get_options(ctx)
    env = (
        {**os.environ, "RECEIPTS_HOME": str(options.home)}
        if options.home is not None
        else os.environ
    )
    try:
        with open_session(Settings.from_env(env), date.today()) as session:
            yield session
    except (typer.Exit, typer.Abort, typer.TyperException):
        raise
    except Exception as error:
        if options.debug:
            raise
        if isinstance(error, ReceiptsError):
            render.print_error(error.message, error.hint)
        else:
            render.print_error(
                f"unexpected failure ({type(error).__name__}).",
                "Run the command again with --debug to see the traceback.",
            )
        raise typer.Exit(1) from None
