import pytest

from src import database
from src.detector import analyze_message


@pytest.fixture(autouse=True)
def test_database(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test.db"
    )
    database.init_db()


def create_sample_message():
    result = analyze_message(
        "2025550101",
        "Please verify your account.",
        database.get_spam_senders()
    )

    return database.save_message(result)


def test_spam_senders():
    senders = database.get_spam_senders()
    assert "2025550101" in senders


def test_save_message():
    message_id = create_sample_message()
    message = database.get_message(message_id)

    assert message["risk_level"] == "HIGH"
    assert message["folder"] == "spam"


def test_get_spam_folder():
    create_sample_message()

    messages = database.get_messages("spam")
    assert len(messages) == 1


def test_report_message():
    message_id = create_sample_message()

    report_id = database.report_message(
        message_id,
        "Suspicious sender"
    )

    assert report_id is not None
    assert database.get_reports()[0]["status"] == "pending"


def test_unflag_message():
    message_id = create_sample_message()

    assert database.unflag_message(message_id)

    message = database.get_message(message_id)

    assert message["folder"] == "inbox"
    assert message["flagged"] is False

    # Original risk assessment is preserved
    assert message["risk_level"] == "HIGH"

    # Shared spam database remains unchanged
    assert "2025550101" in database.get_spam_senders()


def test_default_settings():
    settings = database.get_settings()
    assert settings["filtering"] == "standard"


def test_update_settings():
    database.update_setting("notifications", "false")

    assert database.get_settings()["notifications"] == "false"


def test_invalid_setting():
    with pytest.raises(ValueError):
        database.update_setting("invalid", "value")


def test_missing_message():
    assert database.get_message(999) is None
    assert database.report_message(999, "Spam") is None
    assert database.unflag_message(999) is False
