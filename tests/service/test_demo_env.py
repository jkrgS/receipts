import os
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest

from receipts.service.demo import run_demo
from tests.repos import TempRepo
from tests.service.demos import Recorder, make_commit, make_run

Call = tuple[Sequence[str], Mapping[str, str]]


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[Call]:
    """Every subprocess the demo starts, with the environment it was given."""
    seen: list[Call] = []
    real = subprocess.run

    def spy(
        command: Sequence[str], *, env: Mapping[str, str], **kwargs: Any
    ) -> subprocess.CompletedProcess[Any]:
        """Record the command and its environment, then run it."""
        seen.append((command, dict(env)))
        return real(command, env=env, **kwargs)

    monkeypatch.setattr(subprocess, "run", spy)
    return seen


def play_once(folder: Path, *, no_llm: bool) -> None:
    """Run one commit and two receipts commands, the second with its own environment."""
    recorder = Recorder()
    script = [
        make_commit("a.txt", "a\n", "Add a"),
        make_run("--version"),
        make_run("--version", env={"RECEIPTS_LLM_FAULT": "timeout", "STEP_ONLY": "yes"}),
    ]
    run_demo(script, folder, no_llm=no_llm, show=recorder.show, wait=recorder.wait)


@pytest.fixture
def loud_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Settings of git and receipts that the demo must keep out of its children."""
    for name, value in {
        "GIT_DIR": str(tmp_path / "decoy"),
        "GIT_AUTHOR_NAME": "Someone",
        "GIT_CONFIG_COUNT": "0",
        "GIT_CONFIG_GLOBAL": str(tmp_path / "theirs"),
        "RECEIPTS_HOME": str(tmp_path / "theirs"),
        "RECEIPTS_EXAM_MODE": "inline",
        "RECEIPTS_LLM_TIMEOUT": "7",
        "RECEIPTS_MODEL": "anthropic:claude-sonnet-5-5",
        "RECEIPTS_FALLBACK_MODEL": "",
        "KEPT_BY_THE_DEMO": "yes",
    }.items():
        monkeypatch.setenv(name, value)


@pytest.mark.usefixtures("loud_environment")
@pytest.mark.parametrize("no_llm", [True, False])
def test_every_child_gets_the_learners_environment_less_git_and_receipts_settings(
    tmp_path: Path, calls: list[Call], *, no_llm: bool
) -> None:
    play_once(tmp_path / "demo", no_llm=no_llm)

    assert [command[0] for command, _ in calls[:4]] == ["git"] * 4
    assert len(calls) == 7
    for _, env in calls:
        assert env["KEPT_BY_THE_DEMO"] == "yes"
        assert env["PATH"] == os.environ["PATH"]
        assert env["GIT_CONFIG_GLOBAL"] == os.devnull
        assert env["GIT_CONFIG_NOSYSTEM"] == "1"
        assert env["RECEIPTS_MODEL"] == "anthropic:claude-sonnet-5-5"
        assert env["RECEIPTS_FALLBACK_MODEL"] == ""
        assert {"GIT_DIR", "GIT_AUTHOR_NAME", "GIT_CONFIG_COUNT", "RECEIPTS_HOME"}.isdisjoint(env)
        assert "RECEIPTS_LLM_TIMEOUT" not in env
        assert env.get("RECEIPTS_EXAM_MODE") == ("off" if no_llm else None)


@pytest.mark.usefixtures("loud_environment")
def test_a_steps_own_environment_reaches_only_its_command(
    tmp_path: Path, calls: list[Call]
) -> None:
    play_once(tmp_path / "demo", no_llm=False)

    assert [env.get("RECEIPTS_LLM_FAULT") for _, env in calls] == [None] * 6 + ["timeout"]
    assert [env.get("STEP_ONLY") for _, env in calls] == [None] * 6 + ["yes"]


def test_no_llm_wins_over_a_step_that_sets_the_exam_mode(tmp_path: Path, calls: list[Call]) -> None:
    recorder = Recorder()
    script = [make_run("--version", env={"RECEIPTS_EXAM_MODE": "inline"})]

    run_demo(script, tmp_path / "demo", no_llm=True, show=recorder.show, wait=recorder.wait)

    assert calls[-1][1]["RECEIPTS_EXAM_MODE"] == "off"


@pytest.mark.parametrize("variable", ["GIT_DIR", "GIT_WORK_TREE"])
def test_a_git_variable_in_the_environment_changes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, variable: str
) -> None:
    decoy = TempRepo(tmp_path / "decoy")
    decoy.root.mkdir()
    decoy.git("init", "--bare", "--initial-branch", "main", ".")
    monkeypatch.setenv(variable, str(decoy.root))
    folder = tmp_path / "demo"
    recorder = Recorder()

    run_demo(
        [make_commit("a.txt", "a\n", "Add a"), make_run("--version")],
        folder,
        no_llm=True,
        show=recorder.show,
        wait=recorder.wait,
    )

    monkeypatch.delenv(variable)
    sandbox = TempRepo(folder / "repo")
    assert sandbox.git("log", "--format=%an <%ae> %s").stdout == "Maya <maya@example.com> Add a\n"
    assert list(decoy.root.joinpath("refs", "heads").iterdir()) == []
