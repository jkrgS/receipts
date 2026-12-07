"""The step files' rules; private to the `catalog` package."""

import tomllib
from collections.abc import Mapping

from receipts.catalog._read import CatalogError, find_skill, read_file, require_unique
from receipts.catalog._schema import STEPS
from receipts.domain.catalog import Requirement, StepTemplate
from receipts.domain.skills import Skill


def build_steps(
    by_name: Mapping[str, Skill], steps_toml: Mapping[str, str]
) -> dict[tuple[int, int], tuple[StepTemplate, ...]]:
    """Validate the step files, and group their templates by skill and level in file order."""
    grouped: dict[tuple[int, int], list[StepTemplate]] = {}
    for file, text in sorted(steps_toml.items()):
        where = f"steps/{file}"
        entry = read_file(where, STEPS, tomllib.loads, text)
        skill = find_skill(where, "skill", by_name, entry.skill)
        if file != f"{skill.slug}.toml":
            raise CatalogError(f"{where}: skill: '{skill.name}' belongs in {skill.slug}.toml")
        require_unique(where, "step key", ((step.key, step.title) for step in entry.step))
        for step in entry.step:
            grouped.setdefault((skill.id, step.level), []).append(
                StepTemplate(
                    skill_id=skill.id,
                    level=step.level,
                    key=step.key,
                    title=step.title,
                    objective=step.objective,
                    task=step.task,
                    minutes=step.minutes,
                    rubric=step.rubric,
                    proof=tuple(
                        Requirement(proof.detector, proof.min_hits, proof.symbol)
                        for proof in step.proof
                    ),
                    curated=True,
                )
            )
    return {key: tuple(templates) for key, templates in grouped.items()}
