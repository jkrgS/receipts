"""Helpers the hook tests share: the hook's text as it should be, and a hook that isn't ours."""

import shlex
import sys
from pathlib import Path

from receipts.service.hooks import MARKER
from tests.repos import TempRepo

FOREIGN = "#!/bin/sh\necho mine\n"


def build_expected_hook(home: Path, handle: str, root: Path) -> str:
    """Return the hook's text, written out the way evidence spec §7 shows it."""
    quote = shlex.quote
    return (
        "#!/bin/sh\n"
        f"{MARKER}\n"
        '[ -x "$(dirname "$0")/post-commit.local" ] && "$(dirname "$0")/post-commit.local" "$@"\n'
        f"{quote(sys.executable)} -P -m receipts --home {quote(str(home))}"
        f" --profile {quote(handle)} verify --hook --repo {quote(str(root))} || true\n"
    )


def find_hooks_folder(repo: TempRepo) -> Path:
    """Return the repository's own hooks folder."""
    return repo.root.resolve() / ".git" / "hooks"


def write_foreign_hook(folder: Path, name: str = "post-commit", text: str = FOREIGN) -> Path:
    """Write a hook of the learner's own, and return its path."""
    folder.mkdir(parents=True, exist_ok=True)
    hook = folder / name
    hook.write_text(text, encoding="utf-8")
    hook.chmod(0o755)
    return hook
