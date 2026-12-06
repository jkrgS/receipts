from receipts.errors import ReceiptsError


def test_receipts_error_carries_message_and_hint() -> None:
    error = ReceiptsError("No profile.", "Run receipts init.")

    assert str(error) == "No profile."
    assert error.message == "No profile."
    assert error.hint == "Run receipts init."


def test_receipts_error_hint_is_optional() -> None:
    assert ReceiptsError("No profile.").hint is None
