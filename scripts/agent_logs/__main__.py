"""Write curated, scrubbed transcripts of opencode sessions: `python -m scripts.agent_logs`."""

import argparse
import getpass
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from scripts.agent_logs.curate import curate, find_unknown_ids
from scripts.agent_logs.export import (
    Exporter,
    ExportError,
    GitError,
    Session,
    find_info_dir,
    find_sessions,
    run_opencode,
)
from scripts.agent_logs.lists import ListError, read_denylist, read_ids
from scripts.agent_logs.render import Page, render_index, render_page
from scripts.agent_logs.scrub import Rules, build_rules, find_leaks, scrub_items, scrub_text

INDEX = "sessions.md"
EARLIER_TRANSCRIPT = re.compile(r"\d{2,3}-[a-z0-9-]+\.md")
PREFIX = "agent-logs:"


class RunError(Exception):
    """The run can't go on; each argument is a line to print."""


@dataclass(frozen=True, slots=True)
class ListPaths:
    """Where the denylist, the keep list and the cut list are."""

    denylist: Path
    keep: Path
    cut: Path

    @classmethod
    def in_folder(cls, info: Path) -> Self:
        """Name the three lists as git's `info` folder holds them."""
        return cls(info / "denylist", info / "agent-logs-keep", info / "agent-logs-cut")


@dataclass(frozen=True, slots=True)
class Output:
    """One file to write, and what a problem with it is called: a session's id, or the index."""

    label: str
    name: str
    text: str


def build_pages(
    sessions: Sequence[Session], keep: frozenset[str], cut: frozenset[str], rules: Rules
) -> list[Page]:
    """Curate and scrub each session into a page, numbered in the order the sessions started."""
    numbers = {session.id: number for number, session in enumerate(sessions, 1)}
    return [
        Page(
            number=numbers[session.id],
            title=scrub_text(" ".join(session.title.split()), rules) or "Untitled session",
            agent=scrub_text(session.agent, rules),
            model=scrub_text(session.model, rules),
            started_ms=session.created_ms,
            parent=numbers.get(session.parent_id or ""),
            items=tuple(scrub_items(curate(session, keep, cut), rules)),
        )
        for session in sessions
    ]


def build_outputs(sessions: Sequence[Session], pages: Sequence[Page]) -> list[Output]:
    """Render every transcript and the index."""
    names = {page.number: page.name for page in pages}
    transcripts = [
        Output(session.id, page.name, render_page(page, names))
        for session, page in zip(sessions, pages, strict=True)
    ]
    return [*transcripts, Output("the index", INDEX, render_index(pages))]


def find_problems(outputs: Sequence[Output], rules: Rules) -> list[str]:
    """Name each session and kind of pattern that still matches what would be written."""
    return [
        f"{output.label}: {kind}"
        for output in outputs
        for kind in find_leaks(f"{output.name}\n{output.text}", rules)
    ]


def write_outputs(out: Path, outputs: Sequence[Output]) -> None:
    """Remove an earlier run's files from `out`, leave the rest, and write the new ones."""
    try:
        encoded = [(output.name, output.text.encode("utf-8")) for output in outputs]
        out.mkdir(parents=True, exist_ok=True)
        for earlier in out.iterdir():
            if earlier.is_file() and (
                earlier.name == INDEX or EARLIER_TRANSCRIPT.fullmatch(earlier.name)
            ):
                earlier.unlink()
        for name, data in encoded:
            (out / name).write_bytes(data)
    except (OSError, UnicodeError) as error:
        raise RunError(f"cannot write the transcripts ({type(error).__name__})") from error


def _show_folder(folder: Path) -> str:
    """Name a folder as the run's message shows it, the home folder as `~`."""
    try:
        relative = folder.relative_to(Path.home())
    except (ValueError, RuntimeError):
        return str(folder)
    return f"~/{relative}" if relative.parts else "~"


def _fail(*problems: str) -> int:
    for problem in problems:
        print(f"{PREFIX} {problem}", file=sys.stderr)
    return 1


def _build(
    ids: Sequence[str], exporter: Exporter, paths: ListPaths, account: str
) -> tuple[list[Session], list[Output], Rules]:
    names = read_denylist(paths.denylist)
    keep, cut = read_ids(paths.keep), read_ids(paths.cut)
    sessions = find_sessions(ids, exporter)
    if unknown := find_unknown_ids(keep | cut, sessions):
        raise RunError(*(f"{listed} is listed, but no session holds it" for listed in unknown))
    rules = build_rules(account, names)
    return sessions, build_outputs(sessions, build_pages(sessions, keep, cut, rules)), rules


def run(ids: Sequence[str], out: Path, exporter: Exporter, paths: ListPaths, account: str) -> int:
    """Write the transcripts of the sessions, or write nothing and return 1 saying why."""
    try:
        sessions, outputs, rules = _build(ids, exporter, paths, account)
        if problems := find_problems(outputs, rules):
            raise RunError(*problems, "nothing was written")
        write_outputs(out, outputs)
    except (ListError, ExportError) as error:
        return _fail(str(error))
    except RunError as error:
        return _fail(*error.args)
    print(f"Wrote {len(sessions)} transcripts to {_show_folder(out)}.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Parse the command line, find the real lists, and run against opencode."""
    parser = argparse.ArgumentParser(prog="python -m scripts.agent_logs", description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=Path("agent-logs"), help="the transcripts' folder"
    )
    parser.add_argument("sessions", nargs="+", metavar="SESSION_ID")
    args = parser.parse_args(argv)
    try:
        paths = ListPaths.in_folder(find_info_dir(Path.cwd()))
    except GitError as error:
        return _fail(str(error))
    try:
        account = getpass.getuser()
    except (OSError, KeyError):
        return _fail("cannot find the account name")
    return run(args.sessions, args.out, run_opencode, paths, account)


if __name__ == "__main__":
    raise SystemExit(main())
