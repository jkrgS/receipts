import pytest

from receipts.catalog.loader import CatalogError, build_catalog
from receipts.domain.skills import SkillGraph


def make_analogue_toml(*lines: str) -> str:
    """Build a transfer.toml with one analogue; `key = value` lines override its fields."""
    base = {"from": '"Jest"', "to": '"Automation Testing"', "discount": "0.4", "note": '"Ok."'}
    for line in lines:
        key, value = line.split(" = ", 1)
        base[key] = value
    return "[[analogue]]\n" + "\n".join(f"{key} = {value}" for key, value in base.items()) + "\n"


@pytest.mark.parametrize(
    ("transfer", "message"),
    [
        pytest.param("[[analogue]", "transfer.toml: ", id="bad-toml"),
        pytest.param(
            make_analogue_toml('color = "blue"'),
            "transfer.toml: analogue.0.color: Extra inputs",
            id="extra-field",
        ),
        pytest.param(
            make_analogue_toml("discount = 0"),
            "transfer.toml: analogue.0.discount: ",
            id="discount-zero",
        ),
        pytest.param(
            make_analogue_toml("discount = 1"),
            "transfer.toml: analogue.0.discount: ",
            id="discount-one",
        ),
        pytest.param(
            make_analogue_toml("discount = 1.5"),
            "transfer.toml: analogue.0.discount: ",
            id="discount-above-one",
        ),
        pytest.param(
            make_analogue_toml('note = ""'), "transfer.toml: analogue.0.note: ", id="note-empty"
        ),
        pytest.param(
            make_analogue_toml('note = "  "'), "transfer.toml: analogue.0.note: ", id="note-blank"
        ),
        pytest.param(
            make_analogue_toml('from = "Cobol"'),
            "transfer.toml: analogue Cobol -> Automation Testing: 'Cobol' is not a skill",
            id="unknown-source",
        ),
        pytest.param(
            make_analogue_toml('to = "Cobol"'),
            "transfer.toml: analogue Jest -> Cobol: 'Cobol' is not a skill",
            id="unknown-target",
        ),
        pytest.param(
            make_analogue_toml('to = "Jest"'),
            "transfer.toml: analogue Jest -> Jest: both ends are the same skill",
            id="same-skill",
        ),
        pytest.param(
            make_analogue_toml() + make_analogue_toml(),
            "transfer.toml: analogue Jest -> Automation Testing: the pair is listed twice",
            id="repeated-pair",
        ),
    ],
)
def test_build_catalog_rejects_transfer(graph: SkillGraph, transfer: str, message: str) -> None:
    with pytest.raises(CatalogError) as caught:
        build_catalog(graph, "", transfer, {}, "v1")

    assert message in caught.value.message
    assert caught.value.hint is None


def test_a_pair_may_run_both_ways(graph: SkillGraph) -> None:
    transfer = make_analogue_toml('from = "MySQL"', 'to = "PostgreSQL"') + make_analogue_toml(
        'from = "PostgreSQL"', 'to = "MySQL"'
    )

    assert len(build_catalog(graph, "", transfer, {}, "v1").analogues) == 2
