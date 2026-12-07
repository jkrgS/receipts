# /// script
# requires-python = ">=3.13"
# dependencies = []
# ///
"""Check commit messages against docs/conventions.md and the work log."""

import re
import subprocess
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path

TYPES = frozenset({"build", "chore", "ci", "docs", "feat", "fix", "perf", "refactor", "test"})
SCOPES = frozenset(
    {
        "cli",
        "service",
        "domain",
        "catalog",
        "evidence",
        "examiner",
        "store",
        "data",
        "agent",
        "ci",
        "deps",
        "docs",
        "specs",
        "plan",
        "worklog",
        "settings",
        "githooks",
    }
)
MAX_SUBJECT_LENGTH = 72
MAX_BODY_LINE_LENGTH = 72
WORKLOG = ".worklog/README.md"
PREFIX = "commit-msg:"
HINT = "Your message is in .git/COMMIT_EDITMSG: fix it and run git commit -e -F .git/COMMIT_EDITMSG"

_SUBJECT = re.compile(r"(?P<type>[^\s(!:]+)(?:\((?P<scope>[^()]*)\))?!?: \S.*")
_DECISION_ID = re.compile(r"D[1-9][0-9]*")
_CO_AUTHOR = re.compile(r"^\s*co-authored-by\s*:", re.IGNORECASE | re.MULTILINE)
_ATTRIBUTION = re.compile(r"^[^A-Za-z\n]*Generated (?:with|by)\b", re.MULTILINE)
_SCISSORS = re.compile(r"# -+ >8 -+\s*")
_UNBREAKABLE = re.compile(r"\s*(?:(?:[-*]|\d+\.)\s+)?\S*")


def clean(raw: str) -> str:
    """Drop comment lines and everything from git's scissors line on."""
    kept: list[str] = []
    for line in raw.splitlines():
        if _SCISSORS.fullmatch(line):
            break
        if not line.startswith("#"):
            kept.append(line)
    return "\n".join(kept).strip()


def _check_subject(subject: str) -> list[str]:
    if (parsed := _SUBJECT.fullmatch(subject)) is None:
        return ["the first line must look like type(scope): description"]
    problems: list[str] = []
    kind, scope = parsed["type"], parsed["scope"]
    if kind not in TYPES:
        problems.append(f"type '{kind}' is not allowed; use one of {', '.join(sorted(TYPES))}")
    if scope is not None and scope not in SCOPES:
        problems.append(f"scope '{scope}' is not allowed; use one of {', '.join(sorted(SCOPES))}")
    return problems


def _read_decisions(message: str) -> list[str]:
    """Return the value of every Decision trailer, as `git log %(trailers)` would read them."""
    parsed = subprocess.run(
        ["git", "interpret-trailers", "--parse"],
        input=f"{message}\n",
        capture_output=True,
        encoding="utf-8",
        check=True,
    )
    pairs = (line.partition(":") for line in parsed.stdout.splitlines())
    return [value.strip() for key, _, value in pairs if key.strip().lower() == "decision"]


def _find_wide_lines(lines: Sequence[str]) -> list[str]:
    """Report the body lines past the limit, except those that can't break, as a URL can't."""
    return [
        f"body line {number} has {len(line)} characters; the limit is {MAX_BODY_LINE_LENGTH}"
        for number, line in enumerate(lines[1:], start=2)
        if len(line) > MAX_BODY_LINE_LENGTH and not _UNBREAKABLE.fullmatch(line)
    ]


def check_message(message: str, worklog: str, *, body_width: bool = False) -> list[str]:
    """Return the problems with a cleaned commit message; empty when it is fine."""
    lines = message.splitlines() or [""]
    problems = _check_subject(lines[0])
    if len(lines[0]) > MAX_SUBJECT_LENGTH:
        problems.append(
            f"the first line has {len(lines[0])} characters; the limit is {MAX_SUBJECT_LENGTH}"
        )
    if len(lines) > 1 and lines[1].strip():
        problems.append("the body must follow a blank line")
    if body_width:
        problems += _find_wide_lines(lines)
    values = _read_decisions(message)
    valid = [value for value in values if _DECISION_ID.fullmatch(value)]
    problems += [
        f"a Decision trailer takes exactly one ID such as D4, not '{value}'"
        for value in values
        if value not in valid
    ]
    problems += [
        f"{decision} is not logged in {WORKLOG}"
        for decision in dict.fromkeys(valid)
        if not re.search(rf"^### {decision}\. ", worklog, re.MULTILINE)
    ]
    if _CO_AUTHOR.search(message):
        problems.append("Co-authored-by lines are not allowed")
    if _ATTRIBUTION.search(message):
        problems.append("AI attribution lines are not allowed")
    return problems


def run_git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run git and capture its output; raise when it fails, unless the caller reads the code."""
    return subprocess.run(["git", *args], capture_output=True, encoding="utf-8", check=check)


def _show(spec: str) -> str:
    """Return a file's text from git, or an empty string when it doesn't exist."""
    shown = run_git("show", spec, check=False)
    return shown.stdout if shown.returncode == 0 else ""


def _report(problems: Iterable[str]) -> None:
    for problem in problems:
        print(f"{PREFIX} {problem}", file=sys.stderr)


def _check_hook(message_file: Path) -> int:
    message = clean(message_file.read_text(encoding="utf-8"))
    if not message:
        return 0
    problems = check_message(message, _show(f":{WORKLOG}"), body_width=True)
    if problems:
        _report([*problems, HINT])
    return 1 if problems else 0


def _check_range(revs: str) -> int:
    listed = run_git("rev-list", "--no-merges", "--reverse", revs, check=False)
    if listed.returncode != 0:
        _report([f"git rev-list failed: {listed.stderr.strip()}"])
        return 1
    shas = listed.stdout.split()
    problems = [
        f"{sha[:7]}: {problem}"
        for sha in shas
        for problem in check_message(
            run_git("log", "-1", "--format=%B", sha).stdout.strip(), _show(f"{sha}:{WORKLOG}")
        )
    ]
    if problems:
        _report(problems)
        return 1
    print(f"{PREFIX} checked {len(shas)} {'commit' if len(shas) == 1 else 'commits'}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run as the commit-msg hook (`MSG_FILE`) or as the CI check (`--range REVS`)."""
    match sys.argv[1:] if argv is None else list(argv):
        case ["--range", revs]:
            return _check_range(revs)
        case [message_file] if not message_file.startswith("-"):
            return _check_hook(Path(message_file))
        case _:
            print("usage: commit_msg.py MSG_FILE | --range REVS", file=sys.stderr)
            return 2


if __name__ == "__main__":
    raise SystemExit(main())
