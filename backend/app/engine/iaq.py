"""Indoor Air Quality ladder: budget-aware tiers with computed ACH and indoor PM2.5."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.config.loader import get_corsi_rosenthal_cadr
from app.engine.microenv import compute_indoor_concentration
from app.engine.units import ach, room_volume_m3

BudgetTier = Literal["tier0", "tier1", "tier1_5", "tier2", "tier3"]


@dataclass(frozen=True)
class IAQTier:
    tier: str
    label: str
    cost_inr_approx: str
    description: str
    actions: list[str]
    cadr_m3_per_h: float
    ach_computed: float
    indoor_pm25_low_ugm3: float
    indoor_pm25_central_ugm3: float
    indoor_pm25_high_ugm3: float
    formula_note: str = "ACH = CADR_m3_per_h / room_volume_m3; C_in from mass balance"


def compute_iaq_ladder(
    outdoor_pm25_ugm3: float,
    room_length_m: float,
    room_width_m: float,
    room_height_m: float,
    existing_purifier_cadr_m3_per_h: float = 0.0,
    indoor_source_ugph: float = 0.0,
    home_state: str = "leaky_closed",
) -> list[IAQTier]:
    """Compute IAQ ladder tiers with computed ACH and indoor PM2.5 for each."""
    V = room_volume_m3(room_length_m, room_width_m, room_height_m)

    def _tier(
        label: str,
        cost: str,
        desc: str,
        actions: list[str],
        cadr: float,
    ) -> IAQTier:
        c = compute_indoor_concentration(
            outdoor_pm25_ugm3=outdoor_pm25_ugm3,
            home_state=home_state,
            room_volume_m3=V,
            indoor_source_ugph=indoor_source_ugph,
            cadr_m3_per_h=cadr,
        )
        return IAQTier(
            tier=label,
            label=label,
            cost_inr_approx=cost,
            description=desc,
            actions=actions,
            cadr_m3_per_h=cadr,
            ach_computed=ach(cadr, V) if cadr > 0 else 0.0,
            indoor_pm25_low_ugm3=c.low_ugm3,
            indoor_pm25_central_ugm3=c.central_ugm3,
            indoor_pm25_high_ugm3=c.high_ugm3,
        )

    cr_cadr_central = get_corsi_rosenthal_cadr("central")

    tiers = [
        _tier(
            "Tier 0 — Free Habits",
            "Rs 0",
            "Behavioural changes that cost nothing but reduce indoor PM2.5.",
            [
                "Damp mop instead of dry sweep (reduces resuspension)",
                "No incense/agarbatti/dhoop on severe pollution days",
                "Use kitchen exhaust or chimney during frying (tadka)",
                "Close windows during the worst pollution hours (morning/evening)",
                "Seal visible door/window gaps with foam tape (Rs 50-100)",
                "Designate one 'clean room' and minimise entry during bad days",
            ],
            cadr=0.0,
        ),
        _tier(
            "Tier 1 — Close Gaps",
            "Rs 50-500",
            "Low-cost physical interventions.",
            [
                "Foam weatherstrip tape for doors and windows",
                "Heavy curtains on windows facing traffic",
            ],
            cadr=0.0,
        ),
        _tier(
            "Tier 1.5 — N95/FFP2 Respirator (Outdoors)",
            "Rs 100-400 per mask",
            "Properly fitted N95 or FFP2 for outdoor trips. IMPORTANT: mask must seal fully. "
            "Beards and loose fit significantly reduce protection. Not suitable for infants "
            "or small children. Consult manufacturer guidelines and a doctor for children.",
            [
                "Use NIOSH N95 or EN 149 FFP2 certified respirators only",
                "Fit-check before each use (positive and negative pressure check)",
                "Replace after 8h use or when breathing becomes difficult",
                "Do NOT use for children under 2; use with caution for children 2-5 (consult doctor)",
            ],
            cadr=0.0,
        ),
        _tier(
            "Tier 2 — DIY Corsi-Rosenthal Box",
            "Rs 1,500-3,000",
            "DIY Corsi-Rosenthal box: A box fan plus 4 MERV-13 or better filters taped together. "
            "Published research shows effective PM2.5 reduction at fraction of purifier cost. "
            "Source: Christopherson et al. 2021.",
            [
                "Materials: 1 box fan (20-24 inch), 4 MERV-13 filters (same size), cardboard, tape",
                "Assemble filters around fan edges in a box shape, tape seams",
                "Run on medium or high during severe pollution hours",
                "Replace filters every 3-6 months or when visibly grey",
                "CADR estimate based on published tests; actual may vary by fan model",
            ],
            cadr=cr_cadr_central,
        ),
    ]

    # Tier 3: existing purifier optimisation
    if existing_purifier_cadr_m3_per_h > 0:
        tiers.append(
            _tier(
                "Tier 3 — Optimise Existing Purifier",
                "Rs 0 (you already have it)",
                "Getting the most from an existing air purifier.",
                [
                    "Place purifier away from walls (>=30cm clearance on all sides)",
                    "Run on high speed 30-60 min before bedtime, then auto/eco overnight",
                    "Keep bedroom door closed while running",
                    f"Computed ACH: {ach(existing_purifier_cadr_m3_per_h, V):.1f} h^-1 for this room",
                    "Replace filter per manufacturer schedule (typically 6-12 months)",
                    "Check filter indicator if present; never wash HEPA filters",
                ],
                cadr=existing_purifier_cadr_m3_per_h,
            )
        )
    else:
        tiers.append(
            _tier(
                "Tier 3 — Commercial Purifier (Rs 15,000+)",
                "Rs 15,000+",
                "A certified HEPA purifier for a bedroom-sized room. "
                "Look for CADR rated for your room size (target >=5 ACH).",
                [
                    "Choose a purifier with CADR >= room volume x 5 for bedroom",
                    "Look for HEPA (H13 or better) + activated carbon filter",
                    "Place away from walls, run continuously during severe days",
                    "Budget for filter replacements (Rs 1,500-5,000/year)",
                ],
                cadr=180.0,  # Placeholder until user enters their CADR
            )
        )

    return tiers
