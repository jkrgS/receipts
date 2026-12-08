from pathlib import Path

import pytest

from receipts.domain.demo import DemoStep
from receipts.service import demo
from tests.cli.runner import plain_lines, run_cli, squash
from tests.service.demos import make_commit, make_run

DONE = (
    "Demo done. Its data is in ~/demo; delete the folder when you're done, "
    "or run receipts --home ~/demo/home status to look around."
)
SCRIPT = [
    make_run("--version", say="First."),
    DemoStep("Model.", {}, True, ("--version",), None, ()),
    make_commit("a.txt", "a\n", "Add a b", say="Third."),
]


@pytest.fixture(autouse=True)
def mini_script(monkeypatch: pytest.MonkeyPatch) -> None:
    """Replace the packaged script with a short one, so the command runs in seconds."""
    monkeypatch.setattr(demo, "load_demo_script", lambda: SCRIPT)


@pytest.mark.usefixtures("home")
def test_it_shows_each_step_and_says_where_the_data_is(tmp_path: Path) -> None:
    result = run_cli(tmp_path / "learner", "demo", "--dir", str(tmp_path / "home" / "demo"))

    assert (result.exit_code, result.stderr) == (0, "")
    assert plain_lines(result.stdout) == [
        "# First.",
        "$ receipts --version",
        "# Model.",
        "$ receipts --version",
        "# Third.",
        "$ git commit -m 'Add a b'",
        DONE,
    ]


@pytest.mark.usefixtures("home")
def test_it_ignores_the_home_option_and_leaves_the_learners_data_alone(tmp_path: Path) -> None:
    learner = tmp_path / "learner"

    run_cli(learner, "demo", "--dir", str(tmp_path / "home" / "demo"))

    assert not learner.exists()
    assert (tmp_path / "home" / "demo" / "repo" / ".git").is_dir()


@pytest.mark.usefixtures("home")
def test_no_llm_skips_the_steps_that_need_the_model(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "demo", "--no-llm", "--dir", str(tmp_path / "home" / "demo"))

    assert result.exit_code == 0
    assert "# Model." not in plain_lines(result.stdout)
    assert plain_lines(result.stdout).count("$ receipts --version") == 1


@pytest.mark.usefixtures("home")
def test_pause_asks_for_enter_before_each_step_after_the_first(tmp_path: Path) -> None:
    folder = str(tmp_path / "home" / "demo")

    paused = run_cli(tmp_path, "demo", "--pause", "--dir", folder, stdin="\n\n")
    not_paused = run_cli(tmp_path, "demo", "--dir", str(tmp_path / "other"))

    assert squash(paused.stdout).count("Press Enter to continue.") == 2
    assert "Press Enter" not in not_paused.stdout


@pytest.mark.usefixtures("home")
def test_pause_goes_on_when_the_input_has_ended(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "demo", "--pause", "--dir", str(tmp_path / "home" / "demo"))

    assert result.exit_code == 0
    assert plain_lines(result.stdout)[-1] == DONE


@pytest.mark.usefixtures("home")
def test_a_folder_that_isnt_empty_is_refused(tmp_path: Path) -> None:
    folder = tmp_path / "home" / "demo"
    folder.mkdir()
    (folder / "notes.txt").write_text("mine", encoding="utf-8")

    result = run_cli(tmp_path, "demo", "--dir", str(folder))

    assert result.exit_code == 1
    assert result.stdout == ""
    assert squash(result.stderr) == (
        "Error: ~/demo isn't empty.\nPass --dir with a new or empty folder."
    )
    assert [path.name for path in folder.iterdir()] == ["notes.txt"]


def test_a_file_for_the_folder_is_a_usage_error(tmp_path: Path) -> None:
    file = tmp_path / "demo"
    file.write_text("mine", encoding="utf-8")

    result = run_cli(tmp_path, "demo", "--dir", str(file))

    assert result.exit_code == 2


def test_a_step_that_fails_stops_the_demo_with_its_message(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(demo, "load_demo_script", lambda: [make_run("nonesuch"), SCRIPT[0]])

    result = run_cli(tmp_path, "demo", "--dir", str(tmp_path / "demo"))

    assert result.exit_code == 1
    assert (
        squash(result.stderr)
        == "Error: The demo stopped at step 1: receipts nonesuch exited with 2."
    )
    assert plain_lines(result.stdout) == ["$ receipts nonesuch"]


def test_an_unexpected_failure_prints_a_message_without_a_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(*_args: object, **_kwargs: object) -> Path:
        """Fail the way a bug does, with a path in the message."""
        raise RuntimeError(f"trouble at {tmp_path}")

    monkeypatch.setattr(demo, "run_demo", explode)

    result = run_cli(tmp_path, "demo")

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: unexpected failure (RuntimeError).\n"
        "Run the command again with --debug to see the traceback."
    )


@pytest.mark.parametrize("flag", ["--no-pause", "--no-no-llm", "--llm"])
def test_a_flag_has_no_negated_form(tmp_path: Path, flag: str) -> None:
    result = run_cli(tmp_path, "demo", flag)

    assert result.exit_code == 2
    assert f"No such option: {flag}" in squash(result.stderr)
