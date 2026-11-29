"""Microenvironment indoor concentration model (steady-state mass balance).

Formula:
  C_in = (P * a * C_out + S/V) / (a + k + CADR/V)

where:
  P    = penetration factor (dimensionless)
  a    = air exchange rate (1/h)
  C_out= outdoor PM2.5 (ug/m3)
  S    = indoor source emission rate (ug/h)
  V    = room volume (m3)
  k    = particle deposition rate (1/h)
  CADR = clean air delivery rate of purifier/filter (m3/h)

Returns low/central/high estimates by varying uncertain parameters.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.config.loader import get_indoor_param


@dataclass(frozen=True)
class IndoorConcentrationResult:
    low_ugm3: float
    central_ugm3: float
    high_ugm3: float
    formula: str = "C_in = (P * a * C_out + S/V) / (a + k + CADR/V)"
    assumptions: list[str] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "assumptions",
            self.assumptions
            or [
                "Steady-state mass balance (actual equilibration takes ~1/a hours)",
                "Single-zone model; no room-to-room transport",
                "Uniform mixing assumed",
                "Parameters marked 'assumption' in config/parameters.yaml",
            ],
        )


def compute_indoor_concentration(
    outdoor_pm25_ugm3: float,
    home_state: str,  # "leaky_closed" | "sealed" | "windows_open"
    room_volume_m3: float,
    indoor_source_ugph: float = 0.0,
    cadr_m3_per_h: float = 0.0,
) -> IndoorConcentrationResult:
    """Compute steady-state indoor PM2.5 for low/central/high parameter variants."""
    if outdoor_pm25_ugm3 < 0:
        raise ValueError("outdoor_pm25_ugm3 must be non-negative")
    if room_volume_m3 <= 0:
        raise ValueError("room_volume_m3 must be positive")

    # Map home_state to config keys
    state_map = {
        "leaky_closed": ("leaky_home", "leaky_home_closed"),
        "sealed": ("sealed_room", "sealed_room_closed"),
        "windows_open": ("windows_open", "windows_open"),
    }
    if home_state not in state_map:
        raise ValueError(f"home_state must be one of {list(state_map)}")

    pen_key, ach_key = state_map[home_state]

    results = {}
    for variant in ("low", "central", "high"):
        P = get_indoor_param("penetration_factor", pen_key, variant)
        a = get_indoor_param("air_exchange_rate", ach_key, variant)
        k = get_indoor_param("deposition_rate", "default", variant)
        V = room_volume_m3
        S = indoor_source_ugph
        C_out = outdoor_pm25_ugm3

        numerator = P * a * C_out + S / V
        denominator = a + k + cadr_m3_per_h / V
        C_in = numerator / denominator
        # Clamp to non-negative (edge case: heavy filtration + no source)
        results[variant] = max(0.0, C_in)

    # Sort so low <= central <= high (parameter uncertainty can invert them)
    vals = sorted([results["low"], results["central"], results["high"]])
    return IndoorConcentrationResult(
        low_ugm3=vals[0],
        central_ugm3=vals[1],
        high_ugm3=vals[2],
    )
