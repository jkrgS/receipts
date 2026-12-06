"""The golden paths of the planning spec §5: key, minutes, transfer and dependency rows."""

import pytest

from tests.domain.paths import Row

TYPESCRIPT = ("TypeScript", 4, pytest.approx(0.2875))
EXPRESS = ("Express.js", 4, pytest.approx(0.4025))
JEST = ("Jest", 3, pytest.approx(0.40))
MYSQL = ("MySQL", 3, pytest.approx(0.50))

MAYA_PATH: list[Row] = [
    ("python:1:typed-functions", 32, TYPESCRIPT, ()),
    ("fastapi:1:first-endpoints", 27, EXPRESS, (1,)),
    ("rest-api:1:resource-routes", 40, None, ()),
    ("automation-testing:1:first-tests", 24, JEST, ()),
    ("postgresql:1:connect", 22, MYSQL, ()),
    ("python:2:data-and-errors", 43, TYPESCRIPT, (1,)),
    ("fastapi:2:validated-input", 36, EXPRESS, (2, 6)),
    ("rest-api:2:status-and-errors", 45, None, (3,)),
    ("github-actions:1:ci", 40, None, ()),
    ("jwt:1:tokens", 45, None, ()),
    ("redis:1:cache", 40, None, ()),
    ("automation-testing:2:fixtures-parametrize", 30, JEST, (4,)),
    ("docker:2:slim-and-compose", 60, None, ()),
    ("postgresql:2:migrations-indexes", 30, MYSQL, (5,)),
    ("python:3:idiomatic-flow", 75, None, (6,)),
    ("fastapi:3:depends-and-routers", 75, None, (7, 15)),
    ("rest-api:3:pagination", 60, None, (8,)),
]

# Kubernetes added at level 1 and GitHub Actions removed: row 9 goes and Kubernetes follows JWT.
OVERRIDDEN_PATH: list[Row] = [
    *MAYA_PATH[:8],
    MAYA_PATH[9],
    ("kubernetes:1:practice-l1", 60, None, ()),
    *MAYA_PATH[10:],
]

AI_PATH: list[Row] = [
    ("ai-engineering:1:llm-call", 40, None, ()),
    ("python:1:typed-functions", 32, TYPESCRIPT, ()),
    ("fastapi:1:first-endpoints", 27, EXPRESS, (2,)),
    ("openai-api:1:openai-call", 30, None, ()),
    ("prompt-engineering:1:practice-l1", 60, None, ()),
    ("rag:1:retrieve-generate", 60, None, (1,)),
    ("ai-engineering:2:structured-output", 60, None, (1,)),
    ("python:2:data-and-errors", 43, TYPESCRIPT, (2,)),
    ("langchain:1:practice-l1", 60, None, (2,)),
    ("fastapi:2:validated-input", 36, EXPRESS, (3, 8)),
    ("openai-api:2:practice-l2", 90, None, (4,)),
    ("prompt-engineering:2:practice-l2", 90, None, (5,)),
    ("rag:2:practice-l2", 90, None, (6, 7)),
    ("ai-engineering:3:practice-l3", 120, None, (7,)),
    ("python:3:idiomatic-flow", 75, None, (8,)),
]
