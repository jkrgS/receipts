"""Reading git: the repository around a folder, its HEAD and its remote."""

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Self
from urllib.parse import urlsplit

from receipts.errors import ReceiptsError, format_path, mask_home

_SCP_ADDRESS = re.compile(r"(?:[^@/:]+@)?[^@/:]+:.*")


class NotAGitRepoError(ReceiptsError):
    """A folder that no git repository contains."""

    def __init__(self, start: Path) -> None:
        super().__init__(
            f"{format_path(start)} is not inside a git repository.",
            "Run git init there, or pass a path inside a repository.",
        )
        self.start = start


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

    def _run(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        """Run git in the repository; with `check`, a failure becomes a `ReceiptsError`."""
        if shutil.which("git") is None:
            raise ReceiptsError(
                "git is not installed or not on PATH.", "Install git, then run the command again."
            )
        try:
            return subprocess.run(
                ["git", *args], cwd=self.root, check=check, capture_output=True, encoding="utf-8"
            )
        except subprocess.CalledProcessError as error:
            raise ReceiptsError(
                f"git {args[0]} failed: {mask_home(error.stderr.strip())}"
            ) from None

    def head(self) -> str | None:
        """Return the sha of HEAD, or None before the first commit."""
        result = self._run("rev-parse", "--verify", "--quiet", "HEAD", check=False)
        return result.stdout.strip() if result.returncode == 0 else None

    def remote_url(self) -> str | None:
        """Return the origin's address if it is on a network host, without credentials."""
        result = self._run("remote", "get-url", "origin", check=False)
        return _keep_network_address(result.stdout.strip()) if result.returncode == 0 else None


def _keep_network_address(url: str) -> str | None:
    """Drop the credentials of a URL, keep an scp-style address, and drop anything local."""
    parts = urlsplit(url)
    if parts.scheme == "file":
        return None
    if parts.scheme and parts.hostname:
        return parts._replace(netloc=parts.netloc.rpartition("@")[2]).geturl()
    return url if _SCP_ADDRESS.fullmatch(url) else None
