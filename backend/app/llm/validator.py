"""Number validator: cross-checks numbers in generated LLM text against engine output.

Extracts numeric tokens (including Hindi digits ०-९ and decimals/fractions)
and rejects the response if any numeric figure was invented or hallucinated.
"""

from __future__ import annotations

import math
import re
from typing import Any

# Hindi (Devanagari) digit translation table
_HINDI_TO_ARABIC = str.maketrans("०१२३४५६७८९", "0123456789")

# Regex to match potential numbers (integers, floats, percentages)
_NUMBER_REGEX = re.compile(r"[-+]?\d+(?:\.\d+)?")

# Allowed safe constants (clock hours 0-24, common tiers 0, 1, 2, 3, etc.)
_ALLOWLIST_NUMBERS = {
    0.0,
    1.0,
    2.0,
    3.0,
    4.0,
    5.0,
    6.0,
    7.0,
    8.0,
    9.0,
    10.0,
    11.0,
    12.0,
    13.0,
    14.0,
    15.0,
    16.0,
    17.0,
    18.0,
    19.0,
    20.0,
    21.0,
    22.0,
    23.0,
    24.0,
    30.0,
    45.0,
    60.0,
    100.0,
    95.0,  # e.g. N95
}


def normalize_text_numbers(text: str) -> str:
    """Translate Devanagari numerals to standard digits."""
    return text.translate(_HINDI_TO_ARABIC)


def extract_numbers_from_text(text: str) -> list[float]:
    """Find all numbers appearing in the text string."""
    normalized = normalize_text_numbers(text)
    # Strip common units right after numbers like 200ug or 5km
    cleaned = re.sub(r"(\d+)(?:[a-zA-Zµ%]+)", r"\1", normalized)
    matches = _NUMBER_REGEX.findall(cleaned)
    nums: list[float] = []
    for m in matches:
        try:
            val = float(m)
            if math.isfinite(val):
                nums.append(val)
        except ValueError:
            continue
    return nums


def collect_allowed_numbers(engine_output: Any) -> set[float]:
    """Recursively collect all numeric values present in the engine data dictionary."""
    allowed: set[float] = set()

    def _walk(obj: Any):
        if isinstance(obj, (int, float)):
            if math.isfinite(obj):
                allowed.add(round(float(obj), 2))
                allowed.add(float(round(obj)))
        elif isinstance(obj, dict):
            for v in obj.values():
                _walk(v)
        elif isinstance(obj, (list, tuple, set)):
            for item in obj:
                _walk(item)

    _walk(engine_output)
    return allowed


def validate_coaching_numbers(
    generated_text: str,
    engine_data: dict[str, Any],
    rel_tol: float = 0.03,
    abs_tol: float = 0.5,
) -> tuple[bool, list[float]]:
    """Verify that every number in generated text corresponds to an engine number.

    Returns (is_valid, ungrounded_numbers).
    """
    found_numbers = extract_numbers_from_text(generated_text)
    allowed = collect_allowed_numbers(engine_data)

    ungrounded: list[float] = []
    for num in found_numbers:
        # Check exact membership in safe allowlist (hours, tier numbers, N95)
        if any(math.isclose(num, safe, abs_tol=1e-5) for safe in _ALLOWLIST_NUMBERS):
            continue

        matched = False
        # Check within tolerance of engine-computed numbers
        for a in allowed:
            if math.isclose(num, a, rel_tol=rel_tol, abs_tol=abs_tol):
                matched = True
                break
        if not matched:
            ungrounded.append(num)

    return (len(ungrounded) == 0, ungrounded)
