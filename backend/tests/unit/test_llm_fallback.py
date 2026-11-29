"""Unit tests for the deterministic fallback coaching plan."""

from app.llm.fallback import build_fallback_plan


def test_fallback_plan_en():
    engine_data = {
        "dose": {"central_ug": 185.0},
        "ventilation": {"has_window": False},
        "swaps": [],
    }
    plan = build_fallback_plan(engine_data, has_vulnerable=False, language="en")
    assert "185" in plan.summary
    assert len(plan.schedule) >= 1
    assert len(plan.indoor_tips) >= 1
    assert "medical advice" in plan.caution_note.lower()


def test_fallback_plan_hi():
    engine_data = {
        "dose": {"central_ug": 220.0},
        "ventilation": {"has_window": True, "outdoor_pm25_ugm3": 45.0},
        "swaps": [],
    }
    plan = build_fallback_plan(engine_data, has_vulnerable=True, language="hi")
    assert "२२०" in plan.summary or "220" in plan.summary
    assert "डॉक्टर" in plan.caution_note


def test_fallback_plan_hinglish():
    engine_data = {
        "dose": {"central_ug": 150.0},
        "ventilation": {"has_window": False},
        "swaps": [],
    }
    plan = build_fallback_plan(engine_data, has_vulnerable=True, language="hinglish")
    assert "dose" in plan.summary.lower()
    assert "doctor" in plan.caution_note.lower()
