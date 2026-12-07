"""Matching a step's requirements against the hits a learner's commits earned."""

from collections.abc import Sequence
from datetime import datetime

from receipts.domain.catalog import Requirement
from receipts.domain.hits import StoredHit

type _Recency = tuple[datetime, int]


def requirements_met(
    reqs: Sequence[Requirement], hits: Sequence[StoredHit]
) -> tuple[StoredHit, ...] | None:
    """Return the hits that meet every requirement, by id, or None if one falls short."""
    chosen: dict[int, StoredHit] = {}
    for req in reqs:
        candidates = _list_candidates(req, hits)
        if len(candidates) < req.min_hits:
            return None
        chosen.update((hit.id, hit) for hit in candidates[: req.min_hits])
    return tuple(chosen[hit_id] for hit_id in sorted(chosen))


def pick_evidence(
    reqs: Sequence[Requirement], hits: Sequence[StoredHit], limit: int = 5
) -> tuple[StoredHit, ...]:
    """Return up to `limit` hits to show the examiner, taking one requirement at a time in turn."""
    queues = [iter(_list_candidates(req, hits)) for req in reqs]
    quotas = [req.min_hits for req in reqs]
    taken: dict[int, StoredHit] = {}
    progress = True
    while progress and len(taken) < limit:
        progress = False
        for index, queue in enumerate(queues):
            if quotas[index] == 0:
                continue
            hit = next((hit for hit in queue if hit.id not in taken), None)
            if hit is None:
                quotas[index] = 0
                continue
            taken[hit.id] = hit
            quotas[index] -= 1
            progress = True
            if len(taken) == limit:
                break
    return tuple(taken.values())


def _get_recency(hit: StoredHit) -> _Recency:
    return hit.committed_at, hit.id


def _list_candidates(req: Requirement, hits: Sequence[StoredHit]) -> list[StoredHit]:
    """Return the requirement's hits, newest first, with the same code counted once."""
    newest: dict[tuple[int, str, int, str], StoredHit] = {}
    for hit in hits:
        if hit.detector != req.detector or (req.symbol is not None and hit.symbol != req.symbol):
            continue
        code = (hit.repo_id, hit.path, hit.line_start, hit.symbol)
        if code not in newest or _get_recency(hit) > _get_recency(newest[code]):
            newest[code] = hit
    return sorted(newest.values(), key=_get_recency, reverse=True)
