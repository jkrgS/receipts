"""Goals in the learner's own words: their keys, and the skills the words name."""

import hashlib
import re
from collections.abc import Mapping
from contextlib import suppress

from receipts.domain.profile import Goal, GoalKind
from receipts.domain.skills import SkillGraph, UnknownSkillError

OWN_PREFIX = "own:"
KEYWORD_LEVEL = 2
MAX_OWN_SKILLS = 8
KEYWORD_ALIASES = ("pytest", "postgres", "k8s", "gha", "llm")
CASED_NAMES = frozenset(
    {
        "Agile",
        "Angular",
        "API",
        "Bash",
        "Bootstrap",
        "Cypress",
        "Dart",
        "Design",
        "Flutter",
        "Jest",
        "Mobile",
        "Oracle",
        "Playwright",
        "Postman",
        "Project Management",
        "Scrum",
        "Selenium",
        "Tableau",
        "Tailwind",
        "Vite",
    }
)
_SLUG_LENGTH = 32
_MIN_LETTERS_PHRASE = 3
_WORD_CHARACTER = "A-Za-z0-9"


def own_key(text: str) -> str:
    """Return the key of a goal described as `text`: a slug and a hash, the same in any case."""
    folded = text.casefold()
    slug = re.sub(r"[^a-z0-9]+", "-", folded).strip("-")[:_SLUG_LENGTH].rstrip("-")
    digest = hashlib.sha256(folded.encode()).hexdigest()[:6]
    return f"{OWN_PREFIX}{slug}-{digest}"


def is_own_key(key: str) -> bool:
    """Return whether a goal key belongs to a goal in the learner's own words."""
    return key.startswith(OWN_PREFIX)


def own_goal(text: str, targets: Mapping[int, int]) -> Goal:
    """Return the project goal that `text` describes, with its targets."""
    return Goal(GoalKind.PROJECT, own_key(text), text, dict(targets))


def match_words(text: str, graph: SkillGraph) -> tuple[int, ...]:
    """Return the ids of the skills the text names, in order of first mention, at most eight."""
    taken = [False] * len(text)
    first_mention: dict[int, int] = {}
    for phrase, cased, skill_id in _candidates(graph):
        pattern = re.compile(
            rf"(?<![{_WORD_CHARACTER}]){re.escape(phrase)}(?![{_WORD_CHARACTER}])",
            re.ASCII | (0 if cased else re.IGNORECASE),
        )
        for found in pattern.finditer(text):
            start, end = found.span()
            if any(taken[start:end]):
                continue
            taken[start:end] = [True] * (end - start)
            first_mention[skill_id] = min(start, first_mention.get(skill_id, start))
    return tuple(sorted(first_mention, key=first_mention.__getitem__)[:MAX_OWN_SKILLS])


def _candidates(graph: SkillGraph) -> list[tuple[str, bool, int]]:
    """List the phrases that can name a skill, as (phrase, cased, id), longest first."""
    found: dict[tuple[str, bool], int] = {}
    for skill in graph:
        if skill.name in CASED_NAMES:
            found.setdefault((skill.name, True), skill.id)
            continue
        found.setdefault((skill.name.casefold(), False), skill.id)
        found.setdefault((skill.slug, False), skill.id)
    for alias in KEYWORD_ALIASES:
        with suppress(UnknownSkillError):
            found.setdefault((alias, False), graph.resolve(alias).id)
    ordered = sorted(found, key=lambda key: (-len(key[0]), key[0].casefold(), key[0]))
    return [
        (phrase, cased, found[phrase, cased]) for phrase, cased in ordered if not _too_short(phrase)
    ]


def _too_short(phrase: str) -> bool:
    return len(phrase) < _MIN_LETTERS_PHRASE and phrase.isalpha()
