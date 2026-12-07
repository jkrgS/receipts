import re
from collections.abc import Iterator

from receipts.domain.catalog import Catalog, Requirement, StepTemplate
from receipts.domain.skills import SkillGraph
from tests.catalog.curated import CURATED, Row
from tests.catalog.prose import is_one_sentence


def format_proof(proof: tuple[Requirement, ...]) -> str:
    """Write a proof as `detector xN, ...`, leaving out the count of a single hit."""
    return ", ".join(
        f"{req.detector} x{req.min_hits}" if req.min_hits > 1 else req.detector for req in proof
    )


def list_templates(catalog: Catalog) -> Iterator[StepTemplate]:
    """Yield every curated template of the catalog."""
    for templates in catalog.steps.values():
        yield from templates


def list_texts(template: StepTemplate) -> list[str]:
    """Return every prose field of a template."""
    return [template.title, template.objective, template.task, *template.rubric]


def test_the_packaged_steps_are_the_curated_table(catalog: Catalog, graph: SkillGraph) -> None:
    rows: list[Row] = [
        (
            graph[template.skill_id].name,
            template.level,
            template.key,
            template.title,
            template.minutes,
            format_proof(template.proof),
        )
        for template in list_templates(catalog)
    ]

    assert len(CURATED) == 31
    assert sorted(rows) == sorted(CURATED)


def test_every_packaged_step_is_curated_and_none_has_a_symbol(catalog: Catalog) -> None:
    for template in list_templates(catalog):
        assert template.curated, template.key
        assert all(req.symbol is None for req in template.proof), template.key


def test_every_packaged_objective_is_one_sentence_under_140_characters(catalog: Catalog) -> None:
    for template in list_templates(catalog):
        assert len(template.objective) < 140, template.objective
        assert is_one_sentence(template.objective), template.objective


def test_every_packaged_task_is_one_to_three_sentences(catalog: Catalog) -> None:
    for template in list_templates(catalog):
        sentences = re.findall(r"[.!?](?:\s|$)", template.task)
        assert 1 <= len(sentences) <= 3, template.task


def test_no_packaged_step_text_holds_a_backtick(catalog: Catalog) -> None:
    for template in list_templates(catalog):
        assert not any("`" in text for text in list_texts(template)), template.key
