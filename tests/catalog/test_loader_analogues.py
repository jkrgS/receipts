import pytest

from receipts.catalog.loader import CatalogError, build_catalog
from receipts.domain.skills import SkillGraph


def analogue(*lines: str) -> str:
    base = {"from": '"Jest"', "to": '"Automation Testing"', "discount": "0.4", "note": '"Ok."'}
    for line in lines:
        key = line.split(" = ")[0]
        base[key] = line.split(" = ", 1)[1]
    return "[[analogue]]\n" + "\n".join(f"{key} = {value}" for key, value in base.items()) + "\n"


@pytest.mark.parametrize(
    ("transfer", "message"),
    [
        ("[[analogue]", "transfer.toml: "),
        (analogue('color = "blue"'), "transfer.toml: analogue.0.color: Extra inputs"),
        (analogue("discount = 0"), "transfer.toml: analogue.0.discount: "),
        (analogue("discount = 1"), "transfer.toml: analogue.0.discount: "),
        (analogue("discount = 1.5"), "transfer.toml: analogue.0.discount: "),
        (analogue('note = ""'), "transfer.toml: analogue.0.note: "),
        (analogue('note = "  "'), "transfer.toml: analogue.0.note: "),
        (
            analogue('from = "Cobol"'),
            "transfer.toml: analogue Cobol -> Automation Testing: 'Cobol' is not a skill",
        ),
        (
            analogue('to = "Cobol"'),
            "transfer.toml: analogue Jest -> Cobol: 'Cobol' is not a skill",
        ),
        (
            analogue('to = "Jest"'),
            "transfer.toml: analogue Jest -> Jest: both ends are the same skill",
        ),
        (
            analogue() + analogue(),
            "transfer.toml: analogue Jest -> Automation Testing: the pair is listed twice",
        ),
    ],
)
def test_build_catalog_rejects_transfer(graph: SkillGraph, transfer: str, message: str) -> None:
    with pytest.raises(CatalogError) as caught:
        build_catalog(graph, "", transfer, "v1")

    assert message in caught.value.message
    assert caught.value.hint is None


def test_a_pair_may_run_both_ways(graph: SkillGraph) -> None:
    transfer = analogue('from = "MySQL"', 'to = "PostgreSQL"') + analogue(
        'from = "PostgreSQL"', 'to = "MySQL"'
    )

    assert len(build_catalog(graph, "", transfer, "v1").analogues) == 2
