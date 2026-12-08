from evals.examiner import CaseResult, render_table


def test_the_table_has_a_row_per_case_and_an_accuracy_line() -> None:
    results = [
        CaseResult("pass-a", "pass", "pass", True, "claude-sonnet-5-5", 0, 3.14159),
        CaseResult("needs-work-b", "needs_work", "pass", False, "claude-haiku-5-5", 2, 12.0),
        CaseResult(
            "not-evidence-c", "not_evidence", "failed: timed out after 45 s", False, None, 0, 90.04
        ),
    ]

    assert render_table(results).split("\n") == [
        "| Case | Expected | Outcome | Right | Model | Retries | Seconds |",
        "|---|---|---|---|---|---|---|",
        "| pass-a | pass | pass | ✓ | claude-sonnet-5-5 | 0 | 3.1 |",
        "| needs-work-b | needs_work | pass | ✗ | claude-haiku-5-5 | 2 | 12.0 |",
        "| not-evidence-c | not_evidence | failed: timed out after 45 s | ✗ | - | 0 | 90.0 |",
        "",
        "Accuracy: 1 of 3",
    ]


def test_a_guarded_outcome_shows_what_the_model_said() -> None:
    results = [CaseResult("a", "needs_work", "needs_work", True, "m", 0, 1.0, unguarded="pass")]

    assert (
        render_table(results).split("\n")[2]
        == "| a | needs_work | needs_work (guard: pass) | ✓ | m | 0 | 1.0 |"
    )


def test_the_accuracy_counts_only_the_right_cases() -> None:
    results = [CaseResult(f"case-{n}", "pass", "pass", n % 2 == 0, "m", 0, 1.0) for n in range(12)]

    assert render_table(results).endswith("Accuracy: 6 of 12")
