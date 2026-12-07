import pytest

from receipts.evidence.redact import redact
from tests.evidence.detectors.cases import hits_in
from tests.evidence.detectors.hits import register_spans, register_whole_file

BIG = "".join(f"v{number} = {number}\n" for number in range(1, 201))


@pytest.mark.usefixtures("empty_registry")
@pytest.mark.parametrize(
    ("span", "added", "kept"),
    [
        pytest.param((1, 60), set(range(1, 61)), (1, 60), id="exactly-60-lines"),
        pytest.param((1, 61), {61}, (61, 61), id="61-lines-new-code-only-on-the-last"),
        pytest.param((1, 100), set(range(1, 101)), (1, 60), id="first-60-when-all-added"),
        pytest.param((1, 100), {30}, (1, 60), id="first-60-hold-new-code"),
        pytest.param((1, 100), {60}, (1, 60), id="new-code-on-the-60th-line"),
        pytest.param((1, 100), {61}, (61, 100), id="new-code-just-past-the-first-60"),
        pytest.param((1, 100), {80}, (80, 100), id="from-the-first-new-line-to-the-end"),
        pytest.param((1, 200), {80}, (80, 139), id="from-the-first-new-line-for-60"),
        pytest.param((10, 100), {69}, (10, 69), id="the-60-lines-from-the-match-start"),
        pytest.param((10, 100), {70, 71}, (70, 100), id="first-60-hold-none"),
    ],
)
def test_a_hit_keeps_at_most_60_lines_that_include_new_code(
    span: tuple[int, int], added: set[int], kept: tuple[int, int]
) -> None:
    register_spans([(*span, "big")])

    (hit,) = hits_in("big.md", BIG, added)

    assert (hit.line_start, hit.line_end) == kept
    assert hit.excerpt.split("\n") == BIG.split("\n")[kept[0] - 1 : kept[1]]
    assert hit.added == tuple(sorted(added & set(range(kept[0], kept[1] + 1))))


@pytest.mark.usefixtures("empty_registry")
def test_added_lists_every_added_line_of_the_excerpt_blank_and_comment_lines_too() -> None:
    register_spans([(1, 5, "f")])
    text = "def f():\n    # note\n\n    return 1\n\n"

    (hit,) = hits_in("a.py", text, {1, 2, 3, 5})

    assert hit.added == (1, 2, 3, 5)


@pytest.mark.usefixtures("empty_registry")
def test_added_leaves_out_lines_the_commit_did_not_touch() -> None:
    register_spans([(1, 4, "f")])

    (hit,) = hits_in("a.py", "def f():\n    a = 1\n    b = 2\n    return a\n", {2, 4})

    assert hit.added == (2, 4)


@pytest.mark.usefixtures("empty_registry")
def test_excerpts_are_redacted_and_keep_their_line_count() -> None:
    register_whole_file()
    key = "sk-ant-" + "x" * 24
    text = f'API_KEY = "{key}"\nmail = "maya@example.com"\nprint(1)\n'

    (hit,) = hits_in("a.py", text)

    assert hit.excerpt == redact(text.rstrip("\n"))
    assert "x" * 24 not in hit.excerpt
    assert "maya" not in hit.excerpt
    assert hit.excerpt.count("\n") == 2


@pytest.mark.usefixtures("empty_registry")
def test_detectors_run_in_registry_order_and_matches_in_the_order_the_finder_gives_them() -> None:
    register_spans([(3, 3, "late"), (1, 1, "early")], "demo.first", "*.py")
    register_spans([(2, 2, "other")], "demo.sql", "*.sql")
    register_spans([(2, 2, "second")], "demo.second", "*")

    hits = hits_in("a.py", "a = 1\nb = 2\nc = 3\n")

    assert [(hit.detector, hit.symbol) for hit in hits] == [
        ("demo.first", "late"),
        ("demo.first", "early"),
        ("demo.second", "second"),
    ]


@pytest.mark.usefixtures("empty_registry")
def test_a_detector_that_does_not_apply_to_the_path_is_not_run() -> None:
    register_whole_file("demo.sql", "*.sql")

    assert hits_in("a.py", "a = 1\n") == []
