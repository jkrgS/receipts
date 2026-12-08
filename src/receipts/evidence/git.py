"""Reading git: the repository around a folder, its HEAD, its remote, its commits and its files."""

import shutil
import subprocess
from collections.abc import Iterator
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from types import TracebackType
from typing import IO, Self, cast

from receipts.errors import ReceiptsError, format_path, mask_home
from receipts.evidence._diff import Commit, FileChange, parse_log
from receipts.evidence._remote import keep_network_address

__all__ = ["BlobReader", "Commit", "FileChange", "GitRepo", "NotAGitRepoError"]

_MAX_BLOB_BYTES = 524_288
_DRAIN_CHUNK = 65_536
_LOG_OPTIONS = ("-c", "core.quotepath=off", "-c", "log.showRoot=true")
# Without --diff-filter, because in `git log` it also drops empty and delete-only commits.
_LOG_ARGS = (
    "--reverse",
    "--no-merges",
    "--find-renames",
    "--unified=0",
    "--no-color",
    "--no-ext-diff",
    "--no-textconv",
    "--src-prefix=a/",
    "--dst-prefix=b/",
    "--format=%x1e%H%x1f%cI%x1f%s",
    "-p",
)


class NotAGitRepoError(ReceiptsError):
    """A folder that no git repository contains."""

    def __init__(self, start: Path) -> None:
        super().__init__(
            f"{format_path(start)} is not inside a git repository.",
            "Run git init there, or pass a path inside a repository.",
        )
        self.start = start


def require_git() -> None:
    """Raise a `ReceiptsError` unless the `git` executable is on the path."""
    if shutil.which("git") is None:
        raise ReceiptsError(
            "git is not installed or not on PATH.", "Install git, then run the command again."
        )


class BlobReader:
    """One `git cat-file --batch` process that reads files as a commit held them."""

    def __init__(self, process: subprocess.Popen[bytes]) -> None:
        self._process = process
        self._requests = cast("IO[bytes]", process.stdin)
        self._answers = cast("IO[bytes]", process.stdout)

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        with suppress(BrokenPipeError):
            self._requests.close()
        self._process.__exit__(exc_type, exc, traceback)

    def read(self, sha: str, path: str) -> str | None:
        """Return a file's text at a commit, or None if missing, binary, large or not UTF-8."""
        if "\n" in path:
            return None
        try:
            self._requests.write(f"{sha}:{path}\n".encode())
            self._requests.flush()
            header = self._answers.readline()
        except BrokenPipeError:
            header = b""
        if not header:
            raise ReceiptsError("git cat-file stopped unexpectedly.")
        match header.decode(errors="replace").split():
            case [_, kind, size_text] if size_text.isdecimal():
                size = int(size_text)
            case _:
                return None
        if kind != "blob" or size > _MAX_BLOB_BYTES:
            self._drop(size + 1)
            return None
        answer = self._answers.read(size + 1)
        if len(answer) != size + 1:
            raise ReceiptsError("git cat-file stopped unexpectedly.")
        content = answer[:-1]
        if b"\0" in content:
            return None
        try:
            return content.decode("utf-8")
        except UnicodeDecodeError:
            return None

    def _drop(self, count: int) -> None:
        """Read and discard `count` bytes, so the next answer starts at its header."""
        while count > 0 and (chunk := self._answers.read(min(count, _DRAIN_CHUNK))):
            count -= len(chunk)


@dataclass(frozen=True, slots=True)
class GitRepo:
    """A git repository, read through the git binary."""

    root: Path

    @classmethod
    def discover(cls, start: Path) -> Self:
        """Return the repository that contains `start`, or raise `NotAGitRepoError`."""
        start = start.resolve()
        if not start.is_dir():
            raise NotAGitRepoError(start)
        result = cls(start)._run("rev-parse", "--show-toplevel", check=False)
        if result.returncode != 0:
            raise NotAGitRepoError(start)
        return cls(Path(result.stdout.strip()))

    def _run(
        self, subcommand: str, *args: str, check: bool = True, options: tuple[str, ...] = ()
    ) -> subprocess.CompletedProcess[str]:
        """Run git in the repository; with `check`, a failure becomes a `ReceiptsError`."""
        require_git()
        try:
            return subprocess.run(
                ["git", *options, subcommand, *args],
                cwd=self.root,
                check=check,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
            )
        except subprocess.CalledProcessError as error:
            raise ReceiptsError(
                f"git {subcommand} failed: {mask_home(error.stderr.strip())}"
            ) from None

    def head(self) -> str | None:
        """Return the sha of HEAD, or None before the first commit."""
        result = self._run("rev-parse", "--verify", "--quiet", "HEAD", check=False)
        return result.stdout.strip() if result.returncode == 0 else None

    def remote_url(self) -> str | None:
        """Return the origin's address if it is on a network host, without credentials."""
        result = self._run("remote", "get-url", "origin", check=False)
        return keep_network_address(result.stdout.strip()) if result.returncode == 0 else None

    def hooks_dir(self) -> Path:
        """Return the folder git runs hooks from, which `core.hooksPath` may move."""
        return self._resolve_path("--git-path", "hooks")

    def common_dir(self) -> Path:
        """Return the git folder that every worktree of the repository shares."""
        return self._resolve_path("--git-common-dir")

    def _resolve_path(self, option: str, *args: str) -> Path:
        """Run `git rev-parse` for a path, which git gives relative to the root or in full."""
        return (self.root / self._run("rev-parse", option, *args).stdout.strip()).resolve()

    def is_ancestor(self, older: str, newer: str) -> bool:
        """Return whether `older` is `newer` or one of its ancestors; an unknown commit is not."""
        return self._run("merge-base", "--is-ancestor", older, newer, check=False).returncode == 0

    def changes(self, since: str | None) -> Iterator[tuple[Commit, list[FileChange]]]:
        """Return the commits after `since`, or all of HEAD, oldest first, with added lines."""
        revisions = "HEAD" if since is None else f"{since}..HEAD"
        result = self._run("log", *_LOG_ARGS, revisions, "--", options=_LOG_OPTIONS)
        return parse_log(result.stdout)

    def blobs(self) -> BlobReader:
        """Return a context manager that reads committed files and ends its git process on exit."""
        require_git()
        return BlobReader(
            subprocess.Popen(
                ["git", "cat-file", "--batch"],
                cwd=self.root,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
        )
