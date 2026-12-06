import pytest

from src.detector import analyze_message


def test_legitimate_message():
    result = analyze_message(
        "2025550199",
        "Hi, are we meeting tomorrow?"
    )

    assert result["risk_level"] == "LOW"
    assert result["risk_score"] == 0
    assert result["folder"] == "inbox"


def test_known_spam_sender():
    result = analyze_message(
        "2025550101",
        "Hello"
    )

    assert result["risk_level"] == "HIGH"
    assert result["folder"] == "spam"


def test_suspicious_url_only():
    result = analyze_message(
        "2025550199",
        "Visit https://account-verify.example"
    )

    assert result["risk_level"] == "MEDIUM"
    assert result["folder"] == "inbox"


def test_suspicious_url_and_urgency():
    result = analyze_message(
        "2025550199",
        "Act now at https://account-verify.example"
    )

    assert result["risk_level"] == "HIGH"
    assert result["folder"] == "spam"


def test_sensitive_information():
    result = analyze_message(
        "2025550199",
        "Please enter your credit card number."
    )

    assert "sensitive_information" in result["indicators"]


def test_organization_impersonation():
    result = analyze_message(
        "2025550199",
        "Amazon: verify your account immediately."
    )

    assert (
        "organization_impersonation"
        in result["indicators"]
    )


def test_trusted_url():
    result = analyze_message(
        "2025550199",
        "Visit https://www.amazon.com"
    )

    assert "suspicious_url" not in result["indicators"]
    assert result["risk_level"] == "LOW"


def test_fake_trusted_domain():
    result = analyze_message(
        "2025550199",
        "Visit https://amazon.com.verify.example"
    )

    assert "suspicious_url" in result["indicators"]


def test_sender_normalization():
    result = analyze_message(
        "+1 (202) 555-0101",
        "Hello"
    )

    assert result["risk_level"] == "HIGH"


def test_empty_message():
    with pytest.raises(ValueError):
        analyze_message("2025550199", "")
