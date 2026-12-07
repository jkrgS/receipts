"""`defend`: answer a question about the code behind a step, so the step counts as defended."""

import sys
from typing import Annotated

import typer

from receipts.cli.context import command_session, get_options
from receipts.cli.render import defenses as render_defenses
from receipts.service import defending, profiles


def read_answer() -> str:
    """Read lines from standard input until an empty one, or the end of input."""
    lines = []
    for line in sys.stdin:
        if not line.strip():
            break
        lines.append(line.rstrip("\n"))
    return "\n".join(lines)


def defend_step(
    ctx: typer.Context,
    step: Annotated[str, typer.Argument(help="A step's number, its key, or the start of its key.")],
) -> None:
    """Answer one question about the code you committed for a step; a good answer defends it."""
    with command_session(ctx) as session:
        profile = profiles.load_profile(session, get_options(ctx).handle)
        target = defending.find_defense(session, profile, step)
        render_defenses.print_target(target, session.graph)
        start = defending.ask_defense(session, target)
        render_defenses.print_question(start, session.graph)
        answer = read_answer()
        if answer.strip():
            render_defenses.print_grading()
        result = defending.finish_defense(session, start, answer)
        render_defenses.print_result(result, target.view)
