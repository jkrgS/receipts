"""The temporary git repository that tests build and drive."""

import subprocess
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class TempRepo:
    """A temporary git repository."""

    root: Path

    def git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        """Run git in the repository and capture its output."""
        return subprocess.run(
            ["git", *args], cwd=self.root, check=check, capture_output=True, encoding="utf-8"
        )

    def commit(self, files: Mapping[str, str], message: str) -> str:
        """Write the files, commit everything, and return the new commit's full sha."""
        for name, content in files.items():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        self.git("add", "--all")
        self.git("commit", "--message", message)
        return self.git("rev-parse", "HEAD").stdout.strip()


def commit_subjects(repo: TempRepo, subjects: Iterable[str]) -> list[str]:
    """Commit a new file for each subject, and return the commits' full shas."""
    return [
        repo.commit({f"notes/{n}.txt": f"{n}\n"}, subject) for n, subject in enumerate(subjects)
    ]
