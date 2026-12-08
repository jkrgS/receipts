import pytest

from receipts.catalog.demo import build_demo_script, load_demo_script
from receipts.catalog.loader import CatalogError
from receipts.domain.demo import DemoFile
from tests.personas import MAYA_SKILLS
from tests.practice import MAIN, UTIL

RUN = 'run = ["status"]\n'
FILE = '[[step.file]]\npath = "app/a.py"\ntext = "x = 1\\n"\n'


def test_the_packaged_script_has_mayas_week_in_seven_parts() -> None:
    script = load_demo_script()
    runs = [step.run for step in script if step.run is not None]
    commits = [step.commit for step in script if step.commit is not None]

    assert runs[0] == (
        "init", "--handle", "maya", "--goal", "python-backend", "--daily-minutes", "20",
        "--years", "5",
    )  # fmt: skip
    assert runs[1:11] == [
        ("profile", "skill", "set", name, str(level), "--years", str(years))
        for name, (level, years) in MAYA_SKILLS.items()
    ]
    assert runs[11:] == [
        ("gap", "--add", "Kubernetes", "--remove", "GitHub Actions"),
        ("path",),
        ("verify",),
        ("verify",),
        ("next",),
        ("verify",),
        ("status",),
        ("exam", "--pending"),
        ("export",),
        ("profile", "goal", "set", "ai-engineer-python"),
        ("path",),
    ]
    assert commits == ["Add typed utilities", "Add the items API", "Test the utilities"]


def test_the_packaged_script_commits_the_flow_tests_files() -> None:
    files = [file for step in load_demo_script() for file in step.files]

    assert files[:2] == [DemoFile("app/util.py", UTIL), DemoFile("app/main.py", MAIN)]
    assert files[2].path == "tests/test_util.py"
    assert "def test_is_even() -> None:\n    assert is_even(4)\n" in files[2].text


def test_only_the_first_skill_has_a_say_and_only_the_exam_needs_the_model() -> None:
    script = load_demo_script()

    assert [step.say is None for step in script[1:11]] == [False] + [True] * 9
    assert [step.run for step in script if step.llm] == [("exam", "--pending")]
    verifies = [step.env for step in script if step.run == ("verify",)]
    assert verifies == [{}, {}, {"RECEIPTS_LLM_FAULT": "timeout", "RECEIPTS_LLM_TIMEOUT": "3"}]


def test_the_says_that_the_video_shows_are_true_with_and_without_the_model() -> None:
    script = load_demo_script()
    gap = next(step.say for step in script if step.run and step.run[0] == "gap")
    export = next(step.say for step in script if step.run == ("export",))
    verifies = [step.say for step in script if step.run == ("verify",)]

    assert gap == (
        "The gap is the goal's skills minus what Maya knows, less what transfers;"
        " she adds Kubernetes and drops GitHub Actions."
    )
    assert verifies[:2] == [
        "Verify finds three typed functions and issues her first receipt,"
        " which the examiner can now check.",
        "The app and its two routes earn a second receipt, which the examiner can check too.",
    ]
    assert export == "She exports her proof portfolio: each receipt's commit and evidence, no code."


def test_the_script_is_loaded_once() -> None:
    assert load_demo_script() is load_demo_script()


def test_a_step_reads_every_field() -> None:
    script = build_demo_script(
        f'[[step]]\nsay = "Hi."\nenv = {{ A = "1" }}\nllm = true\n{RUN}\n'
        f'[[step]]\ncommit = "Add a"\n{FILE}'
    )

    assert [(step.say, dict(step.env), step.llm, step.run) for step in script] == [
        ("Hi.", {"A": "1"}, True, ("status",)),
        (None, {}, False, None),
    ]
    assert (script[1].commit, script[1].files) == ("Add a", (DemoFile("app/a.py", "x = 1\n"),))


@pytest.mark.parametrize(
    ("text", "message"),
    [
        pytest.param("[[step]", "demo/script.toml: ", id="bad-toml"),
        pytest.param("", "demo/script.toml: step: Field required", id="no-step"),
        pytest.param(
            "step = []", "demo/script.toml: step: Tuple should have at least 1 item", id="empty"
        ),
        pytest.param(
            f"[[step]]\n{RUN}color = 1\n",
            "demo/script.toml: step.0.color: Extra inputs are not permitted",
            id="unknown-key",
        ),
        pytest.param(
            '[[step]]\nsay = "Hi."\n',
            "demo/script.toml: step.0: Value error, a step has exactly one of run and commit",
            id="neither-run-nor-commit",
        ),
        pytest.param(
            f'[[step]]\n{RUN}commit = "Add a"\n{FILE}',
            "demo/script.toml: step.0: Value error, a step has exactly one of run and commit",
            id="both-run-and-commit",
        ),
        pytest.param(
            '[[step]]\ncommit = "Add a"\n',
            "demo/script.toml: step.0: Value error, only a commit step has files",
            id="commit-without-files",
        ),
        pytest.param(
            f"[[step]]\n{RUN}{FILE}",
            "demo/script.toml: step.0: Value error, only a commit step has files",
            id="run-with-files",
        ),
        pytest.param("[[step]]\nrun = []\n", "demo/script.toml: step.0.run: ", id="empty-run"),
        pytest.param(
            f'[[step]]\nsay = " "\n{RUN}', "demo/script.toml: step.0.say: ", id="blank-say"
        ),
        pytest.param(
            f"[[step]]\nenv = {{ A = 1 }}\n{RUN}", "demo/script.toml: step.0.env.A: ", id="env-int"
        ),
        pytest.param(
            f'[[step]]\nllm = "maybe"\n{RUN}', "demo/script.toml: step.0.llm: ", id="llm-text"
        ),
        pytest.param(
            '[[step]]\ncommit = " "\n' + FILE,
            "demo/script.toml: step.0.commit: ",
            id="blank-commit",
        ),
        pytest.param(
            '[[step]]\ncommit = "Add a"\n[[step.file]]\npath = "/etc/a"\ntext = "x"\n',
            "demo/script.toml: step.0.file.0.path: Value error, a file's path must be relative",
            id="absolute-path",
        ),
        pytest.param(
            '[[step]]\ncommit = "Add a"\n[[step.file]]\npath = "../a"\ntext = "x"\n',
            "demo/script.toml: step.0.file.0.path: Value error, a file's path must be relative",
            id="path-leaves-the-repository",
        ),
        pytest.param(
            '[[step]]\ncommit = "Add a"\n[[step.file]]\npath = "a"\ntext = ""\n',
            "demo/script.toml: step.0.file.0.text: ",
            id="empty-text",
        ),
    ],
)
def test_a_script_that_breaks_a_rule_raises_catalog_error(text: str, message: str) -> None:
    with pytest.raises(CatalogError) as raised:
        build_demo_script(text)

    assert message in raised.value.message
