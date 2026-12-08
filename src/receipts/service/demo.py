"""Use case: replay Maya's week in a sandbox, apart from the learner's own data."""

import os
import shlex
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from receipts.catalog.demo import load_demo_script
from receipts.domain.demo import DemoStep
from receipts.errors import ReceiptsError, format_path, mask_home

__all__ = ["load_demo_script", "run_demo"]

_KEPT_VARIABLES = frozenset({"RECEIPTS_MODEL", "RECEIPTS_FALLBACK_MODEL"})
_MAYA = (("user.name", "Maya"), ("user.email", "maya@example.com"))


def run_demo(
    script: Sequence[DemoStep],
    folder: Path | None,
    *,
    no_llm: bool,
    show: Callable[[str], None],
    wait: Callable[[], None],
) -> Path:
    """Replay the script in a sandbox folder, and return the folder."""
    sandbox = _prepare_folder(folder)
    home, repo = sandbox / "home", sandbox / "repo"
    home.mkdir()
    repo.mkdir()
    _set_up_repo(repo, _build_env({}, no_llm=no_llm))
    started = False
    for number, step in enumerate(script, start=1):
        if no_llm and step.llm:
            continue
        if started:
            wait()
        started = True
        if step.say is not None:
            show(f"# {step.say}")
        env = _build_env(step.env, no_llm=no_llm)
        if step.run is not None:
            _run_receipts(step, number, home, repo, env, show)
        elif step.commit is not None:
            _commit(step, step.commit, number, repo, env, show)
    return sandbox


def _prepare_folder(folder: Path | None) -> Path:
    """Return the sandbox: a new temporary folder, or the empty or missing folder given."""
    if folder is None:
        return Path(tempfile.mkdtemp(prefix="receipts-demo-"))
    folder = folder.expanduser().resolve()
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise ReceiptsError(
            f"{format_path(folder)} isn't empty.", "Pass --dir with a new or empty folder."
        )
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _build_env(extra: Mapping[str, str], *, no_llm: bool) -> dict[str, str]:
    """Return a child's environment: the learner's own, with no git or receipts settings."""
    env = {
        name: value
        for name, value in os.environ.items()
        if name in _KEPT_VARIABLES or not name.startswith(("GIT_", "RECEIPTS_"))
    }
    env |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", **extra}
    if no_llm:
        env["RECEIPTS_EXAM_MODE"] = "off"
    return env


def _run_git(
    args: Sequence[str], repo: Path, env: Mapping[str, str]
) -> subprocess.CompletedProcess[str]:
    """Run git in the repository, capturing what it prints."""
    try:
        return subprocess.run(
            ["git", *args],
            cwd=repo,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
    except FileNotFoundError:
        raise ReceiptsError(
            "git is not installed or not on PATH.", "Install git, then run the command again."
        ) from None


def _set_up_repo(repo: Path, env: Mapping[str, str]) -> None:
    """Make Maya's practice repository, with her identity in its own config only."""
    commands = [("init", "-q", "-b", "main"), *(("config", key, value) for key, value in _MAYA)]
    for args in commands:
        done = _run_git(args, repo, env)
        if done.returncode != 0:
            raise ReceiptsError(
                f"The demo couldn't set up its repository: git {args[0]} exited with "
                f"{done.returncode}.",
                mask_home(done.stderr.strip()) or None,
            )


def _run_receipts(
    step: DemoStep,
    number: int,
    home: Path,
    repo: Path,
    env: Mapping[str, str],
    show: Callable[[str], None],
) -> None:
    """Run one receipts command in the repository, its output going to the terminal."""
    run = step.run or ()
    pairs = "".join(f"{name}={value} " for name, value in step.env.items())
    show(f"$ {pairs}receipts {shlex.join(run)}")
    command = [sys.executable, "-P", "-m", "receipts", "--home", str(home), *run]
    done = subprocess.run(command, cwd=repo, env=env, stdin=subprocess.DEVNULL, check=False)
    if done.returncode != 0:
        raise ReceiptsError(
            f"The demo stopped at step {number}: receipts {run[0]} exited with {done.returncode}."
        )


def _commit(
    step: DemoStep,
    message: str,
    number: int,
    repo: Path,
    env: Mapping[str, str],
    show: Callable[[str], None],
) -> None:
    """Write a commit step's files into the repository, and commit them."""
    for file in step.files:
        target = repo / file.path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(file.text, encoding="utf-8")
    show(f"$ git commit -m {shlex.quote(message)}")
    for args in (
        ("add", "--", *(file.path for file in step.files)),
        ("commit", "-q", "-m", message),
    ):
        done = _run_git(args, repo, env)
        if done.returncode != 0:
            raise ReceiptsError(
                f"The demo stopped at step {number}: git {args[0]} exited with {done.returncode}.",
                mask_home(done.stderr.strip()) or None,
            )
