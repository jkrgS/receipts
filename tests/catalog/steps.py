"""A valid FastAPI step file that the step-loader tests break one rule at a time."""

HEAD = 'skill = "FastAPI"\n'

STEP = """
[[step]]
level = 3
key = "depends-and-routers"
title = "Dependencies and routers"
objective = "Share resources across routes with dependency injection."
task = "Add a dependency and use it in two routes."
minutes = 75
rubric = ["A dependency is injected", "The dependency cleans up", "Routes live in a router"]
proof = [{ detector = "fastapi.depends", min_hits = 2 }, { detector = "fastapi.router" }]
"""

FILE = HEAD + STEP


def edit_step(old: str, new: str, *, head: str = HEAD) -> str:
    """Return a step file whose step has `old` replaced by `new`; `old` must be in the step."""
    assert old in STEP, old
    return head + STEP.replace(old, new)
