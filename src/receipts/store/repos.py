"""Practice repositories linked to a profile."""

import sqlite3
from pathlib import Path

from receipts.domain.profile import RepoLink
from receipts.errors import format_path


class Repos:
    """The `repos` table; roots are stored as `~/…` and expanded on read."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def link(
        self, profile_id: int, root: Path, baseline: str | None, remote: str | None
    ) -> RepoLink:
        """Insert a repository with no scan cursor."""
        with self._connection:
            row = self._connection.execute(
                "INSERT INTO repos (profile_id, root, baseline_sha, remote_url)"
                " VALUES (?, ?, ?, ?) RETURNING id",
                (profile_id, format_path(root), baseline, remote),
            ).fetchone()
        return RepoLink(row["id"], profile_id, root, baseline, None, remote)

    def list_for(self, profile_id: int) -> list[RepoLink]:
        """Return the profile's repositories, by root."""
        rows = self._connection.execute(
            "SELECT id, profile_id, root, baseline_sha, cursor_sha, remote_url FROM repos"
            " WHERE profile_id = ?",
            (profile_id,),
        )
        links = [
            RepoLink(
                row["id"],
                row["profile_id"],
                Path(row["root"]).expanduser(),
                row["baseline_sha"],
                row["cursor_sha"],
                row["remote_url"],
            )
            for row in rows
        ]
        return sorted(links, key=lambda link: link.root)

    def set_cursor(self, repo_id: int, sha: str) -> None:
        """Record the last commit that was scanned."""
        with self._connection:
            self._connection.execute("UPDATE repos SET cursor_sha = ? WHERE id = ?", (sha, repo_id))
