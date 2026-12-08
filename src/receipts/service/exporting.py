"""Use case: the proof portfolio, a Markdown page of what a profile has shown, with no code."""

from pathlib import Path

from receipts.domain.hits import build_commit_link, build_permalink, describe_lines
from receipts.domain.path import Step
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof, StepState
from receipts.domain.receipts import Receipt
from receipts.errors import ReceiptsError, format_path, mask_home
from receipts.evidence.detectors import REGISTRY
from receipts.evidence.redact import redact
from receipts.service.exam_records import read_defense, read_record, view_defense, view_record
from receipts.service.planning import PathView, refresh_path
from receipts.service.session import Session

type _Remotes = dict[int | None, str | None]

_SETTLED = frozenset({StepState.DONE, StepState.SKIPPED})


def export_portfolio(session: Session, profile: Profile, out: Path | None = None) -> str:
    """Return the profile's proof portfolio as Markdown, and write it to `out` when one is given."""
    if out is not None and not out.parent.is_dir():
        raise ReceiptsError(f"{format_path(out.parent)} isn't a folder.")
    view = refresh_path(session, profile)
    remotes: _Remotes = {
        link.id: link.remote_url for link in session.store.repos.list_for(profile.id)
    }
    blocks = [*_write_head(session, profile, view), *_write_body(session, profile, view, remotes)]
    text = "\n\n".join("\n".join(block) for block in blocks)
    if out is not None:
        _write_file(out, text)
    return text


def _write_head(session: Session, profile: Profile, view: PathView) -> list[list[str]]:
    """Write the title, the goal and the counts, each as a block."""
    state = view.progress
    done = sum(entry.state in _SETTLED for entry in state.steps)
    counts = " · ".join(f"{proof} {state.by_proof[proof]}" for proof in Proof)
    return [
        [f"# Proof portfolio: {profile.handle}"],
        [
            f"Goal: {view.path.goal.title} · path revision {view.revision} · "
            f"exported {session.today}"
        ],
        [f"{done} of {len(view.path.steps)} steps done. Proof: {counts}"],
    ]


def _write_body(
    session: Session, profile: Profile, view: PathView, remotes: _Remotes
) -> list[list[str]]:
    """Write a section for each step that has a receipt, then the steps still to do."""
    receipts = session.store.receipts.list_for(profile.id)
    blocks: list[list[str]] = []
    todo: list[str] = []
    for position, step in enumerate(view.path.steps, start=1):
        receipt = receipts.get(step.key)
        if receipt is not None:
            blocks.append(_write_section(session, position, step, receipt, remotes))
        if receipt is None or receipt.proof is Proof.REJECTED:
            todo.append(f"- {position}. {_describe_step(session, step)}")
    if todo:
        blocks.append(["## Still to do", "", *todo])
    return blocks


def _write_section(
    session: Session, position: int, step: Step, receipt: Receipt, remotes: _Remotes
) -> list[str]:
    """Write a step's heading, then each line of its receipt that applies."""
    heading = f"## {position}. {_describe_step(session, step)} · {receipt.proof}"
    body = _write_commit(receipt, remotes) + _write_evidence(session, receipt, remotes)
    body += _write_exam(receipt) + _write_defense(receipt)
    if receipt.skipped_reason is not None:
        body.append(f"- Skipped: {_clean(receipt.skipped_reason)}")
    return [heading, "", *body] if body else [heading]


def _write_commit(receipt: Receipt, remotes: _Remotes) -> list[str]:
    """Write the receipt's commit, linked when its repository is on GitHub."""
    if receipt.commit_sha is None:
        return []
    link = build_commit_link(remotes.get(receipt.repo_id), receipt.commit_sha)
    return [f"- Commit: {_link_code(receipt.commit_sha[:7], link)}"]


def _write_evidence(session: Session, receipt: Receipt, remotes: _Remotes) -> list[str]:
    """Write one line for each hit the receipt links: where it is and what it shows."""
    if receipt.id is None:
        return []
    lines = []
    for hit in session.store.receipts.list_hits(receipt.id):
        place = _link_code(
            f"{hit.path}:{describe_lines(hit)}", build_permalink(remotes.get(hit.repo_id), hit)
        )
        lines.append(f"- Evidence: {place} · {_describe_detector(hit.detector)}")
    return lines


def _write_exam(receipt: Receipt) -> list[str]:
    """Write the receipt's verdict, with the outcome read as the exam block reads it."""
    record = read_record(receipt)
    if record is None:
        return []
    verdict = view_record(record)
    outcome = verdict.outcome.replace("_", " ")
    return [
        f"- Exam: {outcome} at level {verdict.level}, by {verdict.model}: "
        f"{_clean(verdict.reasoning)}"
    ]


def _write_defense(receipt: Receipt) -> list[str]:
    """Write the receipt's defense when it has been graded."""
    stored = read_defense(receipt)
    grade = None if stored is None else view_defense(stored).grade
    if grade is None or grade.mark is None:
        return []
    return [f"- Defense: {grade.mark}, graded by {grade.graded_by}"]


def _write_file(path: Path, text: str) -> None:
    """Write the portfolio to the file, replacing what it held."""
    try:
        path.write_text(f"{text}\n", encoding="utf-8")
    except OSError as error:
        raise ReceiptsError(f"Can't write {format_path(path)}: {error.strerror}.") from error


def _describe_step(session: Session, step: Step) -> str:
    """Return a step's title with its skill and level, as `Typed functions (Python 1)`."""
    skill = session.graph[step.template.skill_id].name
    return f"{step.template.title} ({skill} {step.template.level})"


def _describe_detector(detector_id: str) -> str:
    """Return a detector's description, or its id when none is registered."""
    registered = REGISTRY.get(detector_id)
    return detector_id if registered is None else registered.description


def _link_code(text: str, url: str | None) -> str:
    """Return the text in backticks, as a link when there is a URL to give."""
    return f"`{text}`" if url is None else f"[`{text}`]({url})"


def _clean(text: str) -> str:
    """Return free text on one line, with no home path, email address or secret in it."""
    return " ".join(redact(mask_home(text)).split())
