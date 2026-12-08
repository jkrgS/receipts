from evals.examiner import CaseResult, render_table


def test_the_table_has_a_row_per_case_and_an_accuracy_line() -> None:
    results = [
        CaseResult("pass-a", "pass", "pass", True, 0, 3.14159),
        CaseResult("needs-work-b", "needs_work", "pass", False, 2, 12.0),
        CaseResult(
            "not-evidence-c", "not_evidence", "failed: timed out after 45 s", False, 0, 90.04
        ),
    ]

    assert render_table(results).split("\n") == [
        "| Case | Expected | Outcome | Right | Retries | Seconds |",
        "|---|---|---|---|---|---|",
        "| pass-a | pass | pass | ✓ | 0 | 3.1 |",
        "| needs-work-b | needs_work | pass | ✗ | 2 | 12.0 |",
        "| not-evidence-c | not_evidence | failed: timed out after 45 s | ✗ | 0 | 90.0 |",
        "",
        "Accuracy: 1 of 3",
    ]


def test_the_accuracy_counts_only_the_right_cases() -> None:
    results = [CaseResult(f"case-{n}", "pass", "pass", n % 2 == 0, 0, 1.0) for n in range(12)]

    assert render_table(results).endswith("Accuracy: 6 of 12")
