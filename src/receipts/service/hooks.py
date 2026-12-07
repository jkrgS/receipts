"""The post-commit hook: write it, chain a hook that was already there, and take it away."""

import shlex
import sys
from dataclasses import dataclass
from pathlib import Path

from receipts.domain.profile import Profile, RepoLink
from receipts.errors import ReceiptsError, format_path
from receipts.evidence.git import GitRepo
from receipts.service.session import Session
from receipts.service.verifying import find_repo
from receipts.settings import Settings

MARKER = "# receipts post-commit hook"
_CHAIN = '[ -x "$(dirname "$0")/post-commit.local" ] && "$(dirname "$0")/post-commit.local" "$@"'


@dataclass(frozen=True, slots=True)
class HookChange:
    """What an install or uninstall did, and whether the learner's own hook is involved."""

    repo: RepoLink
    hook: Path
    changed: bool  # the hook was written or removed
    chained: bool  # install or no change: a post-commit.local is there; uninstall: put back


def install_hook(session: Session, profile: Profile, start: Path, *, force: bool) -> HookChange:
    """Write the hook of the linked repository around `start`, chaining a hook that is there."""
    repo = find_repo(session, profile, start)
    hook, local = _locate_hook(repo)
    if _is_there(hook) and not _is_ours(hook):
        if not force:
            raise ReceiptsError(
                f"{format_path(hook)} already exists.",
                "Run receipts hook install --force to keep it: receipts calls it first.",
            )
        if _is_there(local):
            raise ReceiptsError(
                f"{format_path(local)} already exists.",
                "Move it away, then run the install again.",
            )
        hook.rename(local)
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(_build_hook(session.settings, profile.handle, repo.root), encoding="utf-8")
    hook.chmod(0o755)
    return HookChange(repo, hook, changed=True, chained=_is_there(local))


def uninstall_hook(session: Session, profile: Profile, start: Path) -> HookChange:
    """Remove the receipts hook of the repository around `start`, and put the old one back."""
    repo = find_repo(session, profile, start)
    hook, local = _locate_hook(repo)
    if not _is_ours(hook):
        return HookChange(repo, hook, changed=False, chained=_is_there(local))
    hook.unlink()
    restored = _is_there(local)
    if restored:
        local.rename(hook)
    return HookChange(repo, hook, changed=True, chained=restored)


def _locate_hook(repo: RepoLink) -> tuple[Path, Path]:
    """Return the paths of `post-commit` and `post-commit.local`, refusing a folder outside .git."""
    git = GitRepo(repo.root)
    folder = git.hooks_dir()
    if not folder.is_relative_to(git.common_dir()):
        raise ReceiptsError(
            f"{format_path(folder)} is outside .git: core.hooksPath points there.",
            "Unset core.hooksPath for this repository, or add the hook yourself.",
        )
    return folder / "post-commit", folder / "post-commit.local"


def _is_there(path: Path) -> bool:
    """Return whether anything is at the path, a symbolic link that points nowhere included."""
    return path.exists(follow_symlinks=False)


def _is_ours(hook: Path) -> bool:
    """Return whether the file is a hook that receipts wrote, which carries its marker line."""
    return (
        hook.is_file()
        and not hook.is_symlink()
        and MARKER in hook.read_text(encoding="utf-8", errors="replace").splitlines()
    )


def _build_hook(settings: Settings, handle: str, root: Path) -> str:
    """Return the hook's script, with each absolute path and the handle quoted for the shell."""
    # -P keeps the repository's own files off Python's path, so its receipts.py can't take over.
    run = (
        f"{shlex.quote(sys.executable)} -P -m receipts --home {shlex.quote(str(settings.home))} "
        f"--profile {shlex.quote(handle)} verify --hook --repo {shlex.quote(str(root))} || true"
    )
    return "\n".join(["#!/bin/sh", MARKER, _CHAIN, run, ""])
