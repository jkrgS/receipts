# /// script
# requires-python = ">=3.13"
# dependencies = []
# ///
"""Refuse pushes that delete a remote ref or rewrite published history."""

import subprocess
import sys
from collections.abc import Iterable

PREFIX = "pre-push:"


def _is_zero(sha: str) -> bool:
    """Whether a sha is all zeros, in SHA-1 and SHA-256 lengths alike."""
    return not sha.strip("0")


def _check_ref(local_sha: str, remote_ref: str, remote_sha: str) -> str | None:
    if _is_zero(local_sha):
        return f"refusing to delete {remote_ref}"
    if _is_zero(remote_sha):
        return None
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", remote_sha, local_sha],
        capture_output=True,
        check=False,
    )
    match ancestor.returncode:
        case 0:
            return None
        case 1:
            return (
                f"refusing a non-fast-forward push to {remote_ref}: "
                "published history is never rewritten"
            )
        case _:
            return f"cannot check the push to {remote_ref}; run git fetch first"


def check_push(lines: Iterable[str]) -> list[str]:
    """Return the problems with the ref updates git feeds to a pre-push hook."""
    problems: list[str] = []
    for line in lines:
        match line.split():
            case []:
                continue
            case [_, local_sha, remote_ref, remote_sha]:
                if problem := _check_ref(local_sha, remote_ref, remote_sha):
                    problems.append(problem)
            case _:
                problems.append(f"cannot read the push line {line.strip()!r}")
    return problems


def main() -> int:
    """Check the ref updates on stdin; the remote's name and URL arguments are not needed."""
    problems = check_push(sys.stdin)
    for problem in problems:
        print(f"{PREFIX} {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
