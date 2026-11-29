"""Unit tests for the LLM number cross-check validator."""

from app.llm.validator import (
    extract_numbers_from_text,
    normalize_text_numbers,
    validate_coaching_numbers,
)


def test_hindi_numerals_conversion():
    assert normalize_text_numbers("पीएम २.५ का स्तर २५० है") == "पीएम 2.5 का स्तर 250 है"


def test_extract_numbers():
    text = "At 06:00, PM2.5 is 250.5 ug/m3 and dose is 120 ug (45% reduction)."
    nums = extract_numbers_from_text(text)
    assert 6.0 in nums
    assert 0.0 in nums
    assert 250.5 in nums
    assert 120.0 in nums
    assert 45.0 in nums


def test_validate_grounded_numbers():
    engine_data = {
        "dose": {"central_ug": 120.4, "low_ug": 95.0, "high_ug": 160.0},
        "current_pm25": 250.0,
    }
    # Text uses only numbers from engine or allowlist (like hour 6, tier 2)
    text = "At 06:00, Tier 2 action reduces dose to 120 ug from 250 ug/m3 baseline."
    valid, ungrounded = validate_coaching_numbers(text, engine_data)
    assert valid is True
    assert len(ungrounded) == 0


def test_reject_ungrounded_number():
    engine_data = {
        "dose": {"central_ug": 120.0},
        "current_pm25": 200.0,
    }
    # 87.5 is not in engine_data or allowlist
    text = "This action produces an amazing 87.5% drop in your personal exposure."
    valid, ungrounded = validate_coaching_numbers(text, engine_data)
    assert valid is False
    assert 87.5 in ungrounded
