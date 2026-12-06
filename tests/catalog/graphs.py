"""The base skills and edges the graph-loader tests build on."""

import json

SKILLS = json.dumps(
    [
        {"id": 1, "name": "Python", "parent_id": None},
        {"id": 2, "name": "FastAPI", "parent_id": 1},
        {"id": 3, "name": "Docker", "parent_id": None},
        {"id": 4, "name": "Kubernetes", "parent_id": None},
        {"id": 5, "name": "REST API", "parent_id": None},
    ]
)

EDGES = """
builds_on = ["FastAPI"]
extra = [
  { skill = "Kubernetes", requires = "Docker", why = "Kubernetes runs containers." },
  { skill = "Kubernetes", requires = "Python", why = "Operators are written in Python." },
]

[aliases]
k8s = "Kubernetes"
"""


def build_skills_json(*rows: dict[str, object]) -> str:
    """Build a skills.json from the base skills plus extra rows."""
    return json.dumps([*json.loads(SKILLS), *rows])
