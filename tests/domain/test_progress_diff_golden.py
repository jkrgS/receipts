from receipts.domain.catalog import Catalog
from receipts.domain.profile import Profile
from receipts.domain.progress import PathDiff, path_diff
from receipts.domain.skills import SkillGraph
from tests.domain.golden_paths import MAYA_PATH
from tests.domain.golden_progress import MAYA_RECEIPTS
from tests.domain.paths import list_keys, make_ai_profile, plan_for

AI_ADDED = (
    "ai-engineering:1:llm-call",
    "openai-api:1:openai-call",
    "prompt-engineering:1:practice-l1",
    "rag:1:retrieve-generate",
    "ai-engineering:2:structured-output",
    "langchain:1:practice-l1",
    "openai-api:2:practice-l2",
    "prompt-engineering:2:practice-l2",
    "rag:2:practice-l2",
    "ai-engineering:3:practice-l3",
)
AI_KEPT = (
    "python:1:typed-functions",
    "fastapi:1:first-endpoints",
    "python:2:data-and-errors",
    "fastapi:2:validated-input",
    "python:3:idiomatic-flow",
)
AI_CARRIED = ("python:1:typed-functions", "fastapi:1:first-endpoints", "python:2:data-and-errors")
# Rows 3, 4, 5, 8 to 14, 16 and 17 of Maya's golden path.
ROWS_LEFT_OUT = (3, 4, 5, *range(8, 15), 16, 17)


def test_the_diff_from_mayas_golden_path_to_her_ai_path(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    golden = plan_for(maya, graph, catalog)
    ai_path = plan_for(make_ai_profile(maya, graph, catalog), graph, catalog)

    diff = path_diff(list_keys(golden), ai_path, MAYA_RECEIPTS)

    assert diff == PathDiff(
        added=AI_ADDED,
        removed=tuple(MAYA_PATH[row - 1][0] for row in ROWS_LEFT_OUT),
        kept=AI_KEPT,
        carried=AI_CARRIED,
    )


def test_the_diff_from_the_overridden_path_back_to_mayas_golden_path(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    overridden = plan_for(maya, graph, catalog, overridden=True)
    golden = plan_for(maya, graph, catalog)

    diff = path_diff(list_keys(overridden), golden, MAYA_RECEIPTS)

    assert diff == PathDiff(
        added=("github-actions:1:ci",),
        removed=("kubernetes:1:practice-l1",),
        kept=tuple(key for key in list_keys(golden) if key != "github-actions:1:ci"),
        carried=(
            "python:1:typed-functions",
            "fastapi:1:first-endpoints",
            "automation-testing:1:first-tests",
            "postgresql:1:connect",
            "python:2:data-and-errors",
        ),
    )
