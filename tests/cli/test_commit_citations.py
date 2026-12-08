from pathlib import Path

import pytest

from receipts.cli.render.exams import print_verdict
from receipts.domain.exams import CitedLine, VerdictOutcome, VerdictView, describe_place
from receipts.examiner.schema import Citation
from tests.cli.runner import plain_lines, read_plain, run_cli
from tests.examiner.samples import make_grade, make_question, make_verdict
from tests.practice import COMMIT_SUBJECTS
from tests.service.defending import use_grader, use_questioner
from tests.service.examining import OFFLINE, use_examiner

pytestmark = pytest.mark.usefixtures("fixed_today")

LATEST = COMMIT_SUBJECTS[-1]
TEMPLATE_TAIL = "What does it do, and what would break without it?"
HEAD = "Question on Commit messages that explain (Git 1)"


def make_view(citation: CitedLine) -> VerdictView:
    return VerdictView(VerdictOutcome.PASS, 1, "Fine.", (citation,), (), (), "Next.", "m", ())


@pytest.mark.parametrize(
    ("cited", "place"),
    [
        pytest.param(CitedLine("app/util.py", 3, "x"), "app/util.py:3", id="path"),
        pytest.param(CitedLine("", 1, "x", "a1b2c3d"), "commit a1b2c3d", id="commit"),
        pytest.param(CitedLine("", 1, "x"), "commit", id="commit-alone"),
    ],
)
def test_a_citation_reads_as_its_path_and_line_or_as_its_commit(
    cited: CitedLine, place: str
) -> None:
    assert describe_place(cited) == place


@pytest.mark.parametrize("sha", ["a1b2c3d", ""], ids=["with-a-sha", "with-no-sha"])
def test_the_cited_line_names_the_commit_of_a_commit_citation(
    capsys: pytest.CaptureFixture[str], sha: str
) -> None:
    print_verdict(make_view(CitedLine("", 1, "feat: add it", sha)), 0)

    place = f"commit {sha}".strip()
    assert f"  Cited {place}: feat: add it\n" in capsys.readouterr().out


def test_verify_shows_a_verdict_that_cites_a_commit_with_that_commits_sha(
    commits: tuple[Path, list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, shas = commits
    citation = Citation(path="", line=1, quote=LATEST)
    use_examiner(monkeypatch, make_verdict("needs_work", citations=[citation]))

    lines = read_plain(home, "verify")

    assert f"    Cited commit {shas[-1][:7]}: {LATEST}" in lines


def test_receipt_shows_a_verdict_that_cites_a_commit_with_that_commits_sha(
    commits: tuple[Path, list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, shas = commits
    subject = COMMIT_SUBJECTS[1]
    citation = Citation(path="", line=1, quote=subject)
    use_examiner(monkeypatch, make_verdict("needs_work", citations=[citation]))
    run_cli(home, "verify")

    lines = read_plain(home, "receipt", "git:1")

    assert f"  Cited commit {shas[1][:7]}: {subject}" in lines


def test_the_template_question_names_the_commit_and_the_focus_line_reads_as_it(
    commits: tuple[Path, list[str]],
) -> None:
    home, shas = commits
    run_cli(home, "verify")
    result = run_cli(home, "defend", "git:1", stdin="It adds a feature.\n\n")
    lines = plain_lines(result.stdout)

    assert (result.exit_code, result.stderr) == (0, "")
    short = shas[-1][:7]
    assert lines[1:5] == [
        f"{HEAD} (the examiner is unavailable: {OFFLINE}):",
        f"  In commit {short} you wrote: {LATEST} {TEMPLATE_TAIL}",
        f"  commit {short}",
        f"     1 + | {LATEST}",
    ]


def test_the_focus_line_of_a_question_from_the_examiner_names_the_commit_it_quotes(
    commits: tuple[Path, list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, shas = commits
    run_cli(home, "verify")
    question = make_question(Citation(path="", line=1, quote=LATEST))
    use_questioner(monkeypatch, question)
    use_grader(monkeypatch, make_grade("pass"))

    lines = plain_lines(run_cli(home, "defend", "git:1", stdin="It adds a feature.\n\n").stdout)

    assert lines[1:5] == [
        f"{HEAD}, asked by fake-questioner:",
        f"  {question.question}",
        f"  commit {shas[-1][:7]}",
        f"     1 + | {LATEST}",
    ]
