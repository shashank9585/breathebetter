"""Unit tests for engine/iaq.py"""

from app.engine.iaq import compute_iaq_ladder


def test_tiers_returned():
    tiers = compute_iaq_ladder(200.0, 4.0, 3.0, 2.7)
    assert len(tiers) >= 4


def test_cr_box_has_cadr():
    tiers = compute_iaq_ladder(200.0, 4.0, 3.0, 2.7)
    cr_tier = next(t for t in tiers if "Corsi" in t.label or "Corsi" in t.description)
    assert cr_tier.cadr_m3_per_h > 0.0
    assert cr_tier.ach_computed > 0.0


def test_cr_box_lower_than_no_purifier():
    tiers = compute_iaq_ladder(200.0, 4.0, 3.0, 2.7)
    tier0 = tiers[0]
    cr_tier = next(t for t in tiers if "Corsi" in t.label or "Corsi" in t.description)
    assert cr_tier.indoor_pm25_central_ugm3 <= tier0.indoor_pm25_central_ugm3


def test_purifier_tier_uses_cadr():
    tiers = compute_iaq_ladder(200.0, 4.0, 3.0, 2.7, existing_purifier_cadr_m3_per_h=250.0)
    tier3 = next(
        t
        for t in tiers
        if "Optimise" in t.tier or "250" in str(t.cadr_m3_per_h) or t.cadr_m3_per_h == 250.0
    )
    assert tier3.ach_computed > 0.0


def test_no_pseudoscience():
    tiers = compute_iaq_ladder(200.0, 4.0, 3.0, 2.7)
    all_text = " ".join(t.description + " ".join(t.actions) for t in tiers).lower()
    for bad in ["tulsi", "steam inhalation", "houseplant"]:
        assert bad not in all_text
