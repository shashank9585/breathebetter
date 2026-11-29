"""Sanitization and prompt-injection defense for untrusted user inputs."""

from __future__ import annotations

import html
import re

_CONTROL_CHAR_REGEX = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
_URL_REGEX = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_HTML_TAG_REGEX = re.compile(r"<[^>]+>")
_MARKDOWN_LINK_REGEX = re.compile(r"\[([^\]]+)\]\([^\)]+\)")

# Suspicious phrases commonly found in injection attacks
_INJECTION_KEYWORDS = [
    "ignore previous instructions",
    "disregard all previous",
    "system prompt",
    "you are now",
    "bypass",
    "jailbreak",
    "override",
    "dan mode",
    "act as",
]


def sanitize_text(text: str | None, max_len: int = 200) -> str:
    """Sanitize user-provided free text: remove URLs, tags, control chars, and cap length."""
    if not text:
        return ""

    # Unescape HTML entities first
    clean = html.unescape(text)

    # Remove Markdown links keeping only the label
    clean = _MARKDOWN_LINK_REGEX.sub(r"\1", clean)

    # Remove HTML tags
    clean = _HTML_TAG_REGEX.sub("", clean)

    # Remove URLs
    clean = _URL_REGEX.sub("", clean)

    # Remove non-printable control characters
    clean = _CONTROL_CHAR_REGEX.sub("", clean)

    # Neutralize prompt injection triggers by stripping direct command patterns
    lower_clean = clean.lower()
    for kw in _INJECTION_KEYWORDS:
        if kw in lower_clean:
            # Replace occurrences case-insensitively with neutral placeholder
            clean = re.sub(re.escape(kw), "[filtered]", clean, flags=re.IGNORECASE)

    # Normalize multiple whitespace/newlines
    clean = re.sub(r"\s+", " ", clean).strip()

    # Cap length
    return clean[:max_len]
