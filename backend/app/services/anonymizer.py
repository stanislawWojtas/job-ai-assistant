import re

from app.core.constants import (
    EMAIL_PATTERN,
    EMAIL_PLACEHOLDER,
    PHONE_PATTERN,
    PHONE_PLACEHOLDER,
    URL_PATTERN,
    URL_PLACEHOLDER,
)


def anonymize(text: str) -> str:
    """
    Replaces e-mail addresses, links and phone numbers with placeholders before the text leaves the backend.
    Deterministic regular expressions only, so names and addresses are not detected.
    """
    # E-mails first, so the link rule does not cut "jan@github.com" in half; phones last, as links contain digits
    text = re.sub(EMAIL_PATTERN, EMAIL_PLACEHOLDER, text)
    text = re.sub(URL_PATTERN, URL_PLACEHOLDER, text, flags=re.IGNORECASE)
    return re.sub(PHONE_PATTERN, PHONE_PLACEHOLDER, text)
