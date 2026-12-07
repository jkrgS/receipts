"""Detectors for services a backend talks to: JWT libraries and Redis."""

from collections.abc import Iterator

from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.syntax import imports, match_calls


@detector("jwt.encode_decode", description="a JWT encode or decode call")
def find_jwt_calls(context: FileContext) -> Iterator[Match]:
    """Match a `jwt.encode(…)` or `jwt.decode(…)` call in a file that imports jwt or jose."""
    tree = context.tree
    if tree is not None and (imports(tree, "jwt") or imports(tree, "jose")):
        yield from match_calls(tree, "jwt.encode", "jwt.decode")


@detector("redis.client", description="a Redis client or connection")
def find_redis_clients(context: FileContext) -> Iterator[Match]:
    """Match a call of `Redis(…)`, `StrictRedis(…)` or `from_url(…)` in a redis file."""
    if context.tree is not None and imports(context.tree, "redis"):
        yield from match_calls(context.tree, "Redis", "StrictRedis", "from_url")
