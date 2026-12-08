"""Helpers the export tests share: Maya's receipts of every kind, saved through the store."""

import dataclasses
from collections.abc import Sequence
from pathlib import Path

from receipts.domain.hits import Hit
from receipts.domain.path import Step
from receipts.domain.profile import Profile, RepoLink
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.examiner.schema import Defense, ExamRecord
from receipts.service.planning import refresh_path
from receipts.service.session import Session
from tests.examiner.samples import Outcome, make_grade, make_question, make_verdict
from tests.hits import make_hit

GITHUB = "https://github.com/maya/practice.git"
GITLAB = "https://gitlab.com/maya/practice.git"
PYTHON, FASTAPI, REST, TESTING = (
    "python:1:typed-functions",
    "fastapi:1:first-endpoints",
    "rest-api:1:resource-routes",
    "automation-testing:1:first-tests",
)
SHA = "a1b2c3d" + "0" * 33
MESSY = "Both parameters\n  and the return   type are annotated.\n"
TIDY = "Both parameters and the return type are annotated."


def link_remote(session: Session, profile: Profile, root: Path, remote: str | None) -> RepoLink:
    """Link a repository with the given remote to the profile."""
    return session.store.repos.link(profile.id, root, None, remote)


def make_commit_hit(
    detector: str = "python.typed_functions", *, sha: str = SHA, line_start: int = 1
) -> Hit:
    """Build a two-line hit of the commit `sha`, whose path is `app/util.py`."""
    return dataclasses.replace(make_hit(detector, line_start=line_start), commit_sha=sha)


def find_step(session: Session, profile: Profile, key: str) -> Step:
    """Return the step of the current path with this key."""
    return next(step for step in refresh_path(session, profile).path.steps if step.key == key)


def issue_receipt(
    session: Session,
    profile: Profile,
    key: str,
    proof: Proof,
    *,
    repo: RepoLink | None = None,
    hits: Sequence[Hit] = (),
    skipped_reason: str | None = None,
) -> Receipt:
    """Save the hits of a repository and a receipt that links them, at the last hit's commit."""
    step = find_step(session, profile, key)
    ids: tuple[int, ...] = ()
    if repo is not None and hits:
        session.store.hits.save(repo.id, hits)
        wanted = {(hit.detector, hit.commit_sha, hit.line_start) for hit in hits}
        stored = session.store.hits.list_for(profile.id, {hit.detector for hit in hits})
        ids = tuple(
            hit.id for hit in stored if (hit.detector, hit.commit_sha, hit.line_start) in wanted
        )
    receipt = Receipt(
        None,
        profile.id,
        key,
        step.template.skill_id,
        step.template.level,
        proof,
        repo.id if repo is not None else None,
        hits[-1].commit_sha if hits else None,
        ExamStatus.NONE,
        None,
        skipped_reason,
    )
    return session.store.receipts.save(receipt, ids)


def keep_exam(
    session: Session, receipt: Receipt, record: ExamRecord | None, defense: Defense | None = None
) -> Receipt:
    """Save the receipt again with the verdict and the defense it keeps, links as they were."""
    kept = dataclasses.replace(
        receipt,
        verdict_json=None if record is None else record.model_dump_json(),
        defense_json=None if defense is None else defense.model_dump_json(),
    )
    return session.store.receipts.save(kept, None)


def make_record(outcome: Outcome = "pass", reasoning: str = MESSY) -> ExamRecord:
    """Build the verdict a receipt keeps, with the reasoning given."""
    verdict = make_verdict(outcome).model_copy(update={"reasoning": reasoning})
    return ExamRecord(verdict=verdict, model="fake-examiner")


def make_defense(*, graded: bool = True) -> Defense:
    """Build the defense a receipt keeps, with a grade unless it waits for one."""
    return Defense(
        question=make_question(),
        answer="It returns the sum.",
        asked_by="fake-questioner",
        grade=make_grade("pass") if graded else None,
        graded_by="fake-grader" if graded else None,
    )


def issue_every_kind(session: Session, profile: Profile, repo: RepoLink) -> None:
    """Save a defended step, a claimed one, a rejected one and a skipped one, in path order."""
    hits = [make_commit_hit(), make_commit_hit(line_start=5)]
    defended = issue_receipt(session, profile, PYTHON, Proof.DEFENDED, repo=repo, hits=hits)
    keep_exam(session, defended, make_record(), make_defense())
    issue_receipt(session, profile, FASTAPI, Proof.CLAIMED)
    rejected = issue_receipt(
        session,
        profile,
        REST,
        Proof.REJECTED,
        repo=repo,
        hits=[make_commit_hit("rest.verbs", sha="b" * 40)],
    )
    keep_exam(session, rejected, make_record("not_evidence", "The code never routes a verb."))
    issue_receipt(
        session, profile, TESTING, Proof.CLAIMED, skipped_reason="I run pytest\n at work."
    )
