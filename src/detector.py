import re
from urllib.parse import urlparse


RISK_WEIGHTS = {
    "known_spam_sender": 40,
    "suspicious_url": 25,
    "urgent_language": 15,
    "sensitive_information": 20,
    "organization_impersonation": 25,
    "reward_scam": 25,
}

# Synthetic spam senders for prototype testing
KNOWN_SPAM_SENDERS = {
    "2025550101",
    "2025550102",
    "2025550103",
}

URGENT_KEYWORDS = [
    "urgent",
    "immediately",
    "act now",
    "final notice",
    "within 24 hours",
    "account suspended",
    "payment overdue",
    "last chance",
    "claim your prize now",
    "claim now",
    "limited time offer",
    "respond immediately",
]

SENSITIVE_KEYWORDS = [
    "social security number",
    "credit card number",
    "verify your password",
    "bank account number",
    "verification code",
    "confirm your identity",
    "enter your pin",
    "one-time password",
]

REWARD_SCAM_KEYWORDS = [
    "you won",
    "you have won",
    "claim your prize",
    "claim your reward",
    "free gift card",
    "lottery winner",
    "cash prize",
    "you have been selected",
    "claim your winnings",
    "guaranteed prize",
]

ORGANIZATIONS = [
    "paypal",
    "amazon",
    "usps",
    "fedex",
    "irs",
    "chase",
    "bank of america",
    "illinois tollway",
    "apple",
    "microsoft",
]

IMPERSONATION_KEYWORDS = [
    "verify",
    "suspended",
    "payment",
    "confirm",
    "unusual activity",
    "account locked",
]

TRUSTED_DOMAINS = {
    "paypal.com",
    "amazon.com",
    "usps.com",
    "fedex.com",
    "irs.gov",
    "chase.com",
    "bankofamerica.com",
    "illinoistollway.com",
    "apple.com",
    "microsoft.com",
}

SUSPICIOUS_DOMAINS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "toll-payment.example",
    "account-verify.example",
}


def normalize_sender(sender):
    """Normalize a sender's phone number."""
    digits = re.sub(r"\D", "", sender)

    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]

    return digits


def extract_urls(message):
    """Extract HTTP and HTTPS links from a message."""
    return re.findall(
        r"https?://[^\s<>\"']+",
        message,
        flags=re.IGNORECASE,
    )


def is_suspicious_url(url):
    """Check a URL using basic heuristic rules."""
    try:
        parsed = urlparse(url.rstrip(".,!?;)"))
        domain = (parsed.hostname or "").lower()

        if not domain:
            return True

        if parsed.username or parsed.password:
            return True

        if any(
            domain == trusted
            or domain.endswith("." + trusted)
            for trusted in TRUSTED_DOMAINS
        ):
            return False

        if domain in SUSPICIOUS_DOMAINS:
            return True

        if parsed.scheme != "https":
            return True

        suspicious_terms = [
            "verify",
            "secure",
            "login",
            "payment",
            "account",
            "update",
            "claim",
            "prize",
            "reward",
            "winner",
            "giftcard",
            "gift-card",
        ]

        return any(
            term in domain
            for term in suspicious_terms
        )

    except ValueError:
        return True


def analyze_message(sender, message, spam_senders=None):
    """Analyze a message and return its risk assessment."""

    if not message or not message.strip():
        raise ValueError("Message content cannot be empty.")

    if spam_senders is None:
        spam_senders = KNOWN_SPAM_SENDERS

    text = message.lower()
    indicators = []

    # 1. Known spam sender
    if normalize_sender(sender) in spam_senders:
        indicators.append("known_spam_sender")

    # 2. Suspicious URLs
    urls = extract_urls(message)

    if any(is_suspicious_url(url) for url in urls):
        indicators.append("suspicious_url")

    # 3. Urgent language
    if any(word in text for word in URGENT_KEYWORDS):
        indicators.append("urgent_language")

    # 4. Sensitive information requests
    if any(word in text for word in SENSITIVE_KEYWORDS):
        indicators.append("sensitive_information")

    # 5. Possible organization impersonation
    if (
        any(org in text for org in ORGANIZATIONS)
        and any(
            word in text
            for word in IMPERSONATION_KEYWORDS
        )
    ):
        indicators.append("organization_impersonation")

    # 6. Possible reward or prize scam
    if any(word in text for word in REWARD_SCAM_KEYWORDS):
        indicators.append("reward_scam")
               
    # Calculate numerical risk score
    score = sum(
        RISK_WEIGHTS[indicator]
        for indicator in indicators
    )

    # Apply amended classification requirements
    if "known_spam_sender" in indicators:
        risk_level = "HIGH"

    elif (
        "suspicious_url" in indicators
        and len(indicators) > 1
    ):
        risk_level = "HIGH"

    elif score >= 60:
        risk_level = "HIGH"

    elif "suspicious_url" in indicators or score >= 30:
        risk_level = "MEDIUM"

    else:
        risk_level = "LOW"

    # Determine message destination and recommendation
    if risk_level == "HIGH":
        folder = "spam"
        recommendation = (
            "Do not click suspicious links or share personal "
            "information. Verify the message independently."
        )

    elif risk_level == "MEDIUM":
        folder = "inbox"
        recommendation = (
            "Proceed with caution and verify the sender "
            "before responding."
        )

    else:
        folder = "inbox"
        recommendation = (
            "No significant threat indicators detected. "
            "Remain cautious with unfamiliar messages."
        )

    return {
        "sender": sender,
        "message": message,
        "risk_score": score,
        "risk_level": risk_level,
        "indicators": indicators,
        "folder": folder,
        "flagged": risk_level != "LOW",
        "recommendation": recommendation,
    }
