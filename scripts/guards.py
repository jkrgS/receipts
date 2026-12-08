"""The check skill's hackathon guards, which CI runs on every push; they name places, not text."""

import os
import re
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

from scripts.agent_logs.scrub import EMAIL, HOME_PATH, SECRET, USER_FOLDER

PREFIX = "guards:"
# The check skill's Python-only pattern (.claude/skills/check/SKILL.md); a test keeps it identical.
OTHER_STACK = re.compile(
    r"\.(js|mjs|cjs|jsx|ts|tsx|php|go|rb|java|kts?|rs|exs?|cs|swift|dart)$"
    r"|(^|/)(package\.json|composer\.json|go\.mod|Cargo\.toml)$"
)
WORKLOG = ".worklog/README.md"
WORKLOG_LIMIT = 200
BINARY_WINDOW = 8000
EXEMPT_DOMAINS = frozenset({"example.com", "example.org", "example.net"})


def _is_exempt(match: str) -> bool:
    """Say whether an address, less the sentence's dots at its end, may stay in the repository."""
    address = match.rstrip(".")
    return address == "git@github.com" or address.rpartition("@")[2] in EXEMPT_DOMAINS


def _kinds(line: str) -> list[str]:
    """Name the kinds of personal data and secret a line holds, never the text matched."""
    found = {
        "a secret": SECRET.search(line) is not None,
        "an email address": any(not _is_exempt(m[0]) for m in EMAIL.finditer(line)),
        "a home path": HOME_PATH.search(line) is not None,
        "a per-user folder": USER_FOLDER.search(line) is not None,
    }
    return [kind for kind, present in found.items() if present]


def find_problems(files: Mapping[str, str], worklog_lines: int | None) -> list[str]:
    """List what breaks a guard: other stacks' files, then lines that leak, then the work log."""
    paths = sorted(files)
    problems = [f"{path}: another stack's file" for path in paths if OTHER_STACK.search(path)]
    problems += [
        f"{path}:{number}: {kind}"
        for path in paths
        for number, line in enumerate(files[path].split("\n"), 1)
        for kind in _kinds(line)
    ]
    if worklog_lines is not None and worklog_lines >= WORKLOG_LIMIT:
        problems.append(
            f"the work log has {worklog_lines} lines; it must stay under {WORKLOG_LIMIT}"
        )
    return problems


def text_files(root: Path) -> dict[str, str]:
    """Read the files git lists, skipping binary ones as `git grep -I` does."""
    listing = subprocess.run(
        ["git", "ls-files", "-z", "-co", "--exclude-standard"],
        cwd=root,
        capture_output=True,
        check=True,
    ).stdout
    files: dict[str, str] = {}
    for raw in filter(None, listing.split(b"\0")):
        name = os.fsdecode(raw)
        if (root / name).is_file():
            data = (root / name).read_bytes()
            if b"\0" not in data[:BINARY_WINDOW]:
                files[name] = data.decode("utf-8", errors="replace")
    return files


def main() -> int:
    """Run every guard over the repository the working folder is in; return 1 on any problem."""
    root = Path(
        subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True,
            encoding="utf-8",
            check=True,
        ).stdout.removesuffix("\n")
    )
    files = text_files(root)
    worklog = root / WORKLOG
    problems = find_problems(
        files, worklog.read_bytes().count(b"\n") if worklog.is_file() else None
    )
    for problem in problems:
        print(f"{PREFIX} {problem}", file=sys.stderr)
    if problems:
        return 1
    print(f"{PREFIX} {len(files)} files checked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
