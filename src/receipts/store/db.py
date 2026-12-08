"""The SQLite connection, its migrations and the timestamp format."""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

SCHEMA_V1 = """
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE profiles (
  id INTEGER PRIMARY KEY, handle TEXT NOT NULL UNIQUE,
  experience_years REAL NOT NULL DEFAULT 0,
  daily_minutes INTEGER NOT NULL DEFAULT 30 CHECK (daily_minutes > 0),
  goal_key TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE profile_skills (
  profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE, skill_id INTEGER NOT NULL,
  level INTEGER NOT NULL CHECK (level BETWEEN 1 AND 5), years REAL NOT NULL DEFAULT 0,
  PRIMARY KEY (profile_id, skill_id));
CREATE TABLE gap_overrides (
  profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE, skill_id INTEGER NOT NULL,
  action TEXT NOT NULL CHECK (action IN ('add','remove')),
  level INTEGER CHECK (level BETWEEN 1 AND 5),
  PRIMARY KEY (profile_id, skill_id));
CREATE TABLE repos (
  id INTEGER PRIMARY KEY, profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  root TEXT NOT NULL, baseline_sha TEXT, cursor_sha TEXT, remote_url TEXT,
  UNIQUE (profile_id, root));
CREATE TABLE hits (
  id INTEGER PRIMARY KEY, repo_id INTEGER NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
  detector TEXT NOT NULL, commit_sha TEXT NOT NULL, committed_at TEXT NOT NULL,
  path TEXT NOT NULL, line_start INTEGER NOT NULL, line_end INTEGER NOT NULL,
  symbol TEXT NOT NULL, excerpt TEXT NOT NULL,
  added_lines TEXT NOT NULL DEFAULT '[]',
  UNIQUE (repo_id, detector, commit_sha, path, line_start));
CREATE TABLE paths (
  id INTEGER PRIMARY KEY, profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  revision INTEGER NOT NULL, fingerprint TEXT NOT NULL, reason TEXT NOT NULL,
  created_at TEXT NOT NULL, inputs TEXT NOT NULL,
  UNIQUE (profile_id, revision));
CREATE TABLE path_steps (
  path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE, position INTEGER NOT NULL,
  step_key TEXT NOT NULL, skill_id INTEGER NOT NULL, level INTEGER NOT NULL,
  minutes INTEGER NOT NULL, depends_on TEXT NOT NULL,
  PRIMARY KEY (path_id, step_key));
CREATE TABLE receipts (
  id INTEGER PRIMARY KEY, profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  step_key TEXT NOT NULL, skill_id INTEGER NOT NULL, level INTEGER NOT NULL,
  proof TEXT NOT NULL CHECK (proof IN ('claimed','evidenced','examined','defended','rejected')),
  repo_id INTEGER REFERENCES repos(id) ON DELETE SET NULL, commit_sha TEXT,
  exam_status TEXT NOT NULL DEFAULT 'none' CHECK (exam_status IN ('none','pending','done')),
  exam_note TEXT, verdict_json TEXT, defense_json TEXT, skipped_reason TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE (profile_id, step_key));
CREATE TABLE receipt_hits (
  receipt_id INTEGER NOT NULL REFERENCES receipts(id) ON DELETE CASCADE,
  hit_id INTEGER NOT NULL REFERENCES hits(id) ON DELETE CASCADE, PRIMARY KEY (receipt_id, hit_id));
"""

SCHEMA_V2 = """
CREATE TABLE own_goals (
  profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE, key TEXT NOT NULL,
  title TEXT NOT NULL, targets TEXT NOT NULL,
  created_at TEXT NOT NULL, PRIMARY KEY (profile_id, key));
"""

MIGRATIONS: tuple[str, ...] = (SCHEMA_V1, SCHEMA_V2)


def connect(path: Path) -> sqlite3.Connection:
    """Open the database at `path`, creating its folder, and apply the pending migrations."""
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    try:
        for index, script in enumerate(MIGRATIONS):
            if version <= index:
                connection.executescript(
                    f"BEGIN; {script}; PRAGMA user_version = {index + 1}; COMMIT;"
                )
    except sqlite3.Error:
        connection.close()
        raise
    return connection


def now() -> str:
    """Return the current UTC time as ISO 8601 text to the second."""
    return datetime.now(UTC).isoformat(timespec="seconds")
