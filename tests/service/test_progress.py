import dataclasses
from datetime import date

import pytest

from receipts.domain.catalog import Catalog, Requirement
from receipts.domain.path import Step
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof, ReceiptView
from receipts.domain.skills import SkillGraph
from receipts.errors import ReceiptsError
from receipts.service.planning import refresh_path
from receipts.service.profiles import load_profile, set_daily_minutes
from receipts.service.progress import StatusView, describe_detector, describe_proof, show_status
from receipts.service.session import Session
from tests.domain.paths import plan_for
from tests.service.receipts import save_receipt, save_receipts

CLAIMED = ReceiptView(Proof.CLAIMED, False, None, None)
FIRST = "python:1:typed-functions"


@pytest.fixture
def first_step(maya: Profile, graph: SkillGraph, catalog: Catalog) -> Step:
    """The first step of Maya's golden path: typed functions, three hits."""
    return plan_for(maya, graph, catalog).steps[0]


def with_proof(step: Step, *proof: Requirement) -> Step:
    """Return the step with these requirements instead of its own."""
    return dataclasses.replace(step, template=dataclasses.replace(step.template, proof=proof))


def test_the_first_status_refreshes_the_path_and_has_no_eta_change(
    session: Session, stored_maya: Profile
) -> None:
    status = show_status(session, stored_maya)

    assert isinstance(status, StatusView)
    assert status.view == refresh_path(session, stored_maya)
    assert status.view.revision == 1
    assert status.eta_change is None
    assert session.store.profiles.get_last_eta(stored_maya.id) == date(2027, 1, 13)


def test_a_status_with_the_same_eta_changes_by_zero_days(
    session: Session, stored_maya: Profile
) -> None:
    show_status(session, stored_maya)

    assert show_status(session, stored_maya).eta_change == 0


def test_an_eta_that_moved_earlier_is_a_negative_number_of_days(
    session: Session, stored_maya: Profile
) -> None:
    path = show_status(session, stored_maya).view.path
    save_receipt(session, stored_maya.id, path, FIRST, CLAIMED)

    status = show_status(session, stored_maya)

    assert status.view.progress.eta == date(2027, 1, 11)
    assert status.eta_change == -2
    assert session.store.profiles.get_last_eta(stored_maya.id) == date(2027, 1, 11)


def test_an_eta_that_moved_later_is_a_positive_number_of_days(
    session: Session, stored_maya: Profile
) -> None:
    show_status(session, stored_maya)
    set_daily_minutes(session, stored_maya, 10)

    status = show_status(session, load_profile(session, "maya"))

    assert status.view.progress.eta == date(2027, 2, 18)
    assert status.eta_change == 36


def test_a_status_with_nothing_left_forgets_the_eta_and_has_no_change(
    session: Session, stored_maya: Profile
) -> None:
    path = show_status(session, stored_maya).view.path
    save_receipts(session, stored_maya.id, path, {step.key: CLAIMED for step in path.steps})

    status = show_status(session, stored_maya)

    assert (status.view.progress.eta, status.eta_change) == (None, None)
    assert session.store.profiles.get_last_eta(stored_maya.id) is None


def test_the_status_after_nothing_left_has_no_change_when_work_returns(
    session: Session, stored_maya: Profile
) -> None:
    path = show_status(session, stored_maya).view.path
    save_receipts(session, stored_maya.id, path, {step.key: CLAIMED for step in path.steps})
    show_status(session, stored_maya)
    session.store.receipts.save(
        dataclasses.replace(
            session.store.receipts.list_for(stored_maya.id)[FIRST], proof=Proof.REJECTED
        ),
        None,
    )

    assert show_status(session, stored_maya).eta_change is None


def test_a_status_without_a_goal_raises(session: Session, blank_maya: Profile) -> None:
    with pytest.raises(ReceiptsError, match=r"maya has no goal yet\."):
        show_status(session, blank_maya)


def test_describe_proof_gives_each_detectors_description_and_the_count_above_one(
    first_step: Step,
) -> None:
    assert describe_proof(first_step) == (
        "a function with every parameter and its return annotated \u00d73",
    )


def test_describe_proof_gives_one_text_per_requirement_in_order(first_step: Step) -> None:
    step = with_proof(first_step, Requirement("fastapi.app"), Requirement("fastapi.route", 2))

    assert describe_proof(step) == (
        "a FastAPI application object",
        "an endpoint function with an HTTP verb decorator \u00d72",
    )


def test_describe_proof_shows_the_symbol_after_the_description(first_step: Step) -> None:
    step = with_proof(first_step, Requirement("python.typed_functions", 1, "add"))

    assert describe_proof(step) == (
        "a function with every parameter and its return annotated (add)",
    )


def test_describe_proof_shows_count_before_symbol(first_step: Step) -> None:
    step = with_proof(first_step, Requirement("python.typed_functions", 2, "add"))

    assert describe_proof(step) == (
        "a function with every parameter and its return annotated \u00d72 (add)",
    )


def test_describe_proof_falls_back_to_the_id_of_a_detector_no_registry_has(
    first_step: Step,
) -> None:
    step = with_proof(first_step, Requirement("commits.conventional", 2))

    assert describe_proof(step) == ("commits.conventional \u00d72",)


def test_a_registered_detector_reads_as_its_description() -> None:
    assert describe_detector("python.typed_functions") == (
        "a function with every parameter and its return annotated"
    )


def test_a_detector_that_is_not_registered_reads_as_its_id() -> None:
    assert describe_detector("commits.not_built_yet") == "commits.not_built_yet"
