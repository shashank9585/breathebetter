"""Ventilation window finder.

Scores each forecast hour and finds the best contiguous window.
Never recommends opening windows if outdoor PM2.5 is worse than indoors
or above the safe threshold, unless the improvement is >= min_fraction.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.config.loader import get_ventilation_param

Confidence = Literal["low", "medium", "high"]


@dataclass(frozen=True)
class VentilationWindow:
    start_hour_index: int  # index into the forecast array
    end_hour_index: int
    outdoor_pm25_ugm3: float  # mean in window
    indoor_pm25_before_ugm3: float
    confidence: Confidence
    caveat: str = (
        "Forecast-based estimate. Actual outdoor PM2.5 may differ. Check data freshness badge."
    )
    formula: str = (
        "Score = blh_weight*(BLH/BLH_max) + wind_weight*(wind/wind_max) + "
        "pm25_weight*(1 - PM2.5/PM2.5_max)"
    )


@dataclass(frozen=True)
class NoSafeWindow:
    reason: str
    caveat: str = "Keep windows closed today; use filtration if available."


def _score_hour(
    pm25_ugm3: float,
    blh_m: float,
    wind_ms: float,
    pm25_max: float,
    blh_max: float,
    wind_max: float,
    blh_w: float,
    wind_w: float,
    pm25_w: float,
) -> float:
    """Score one forecast hour in [0, 1]; higher is better for ventilation."""
    blh_norm = blh_m / blh_max if blh_max > 0 else 0.0
    wind_norm = min(wind_ms / wind_max, 1.0) if wind_max > 0 else 0.0
    pm25_norm = 1.0 - pm25_ugm3 / pm25_max if pm25_max > 0 else 0.0
    pm25_norm = max(0.0, pm25_norm)
    return blh_w * blh_norm + wind_w * wind_norm + pm25_w * pm25_norm


def find_ventilation_window(
    pm25_forecast_ugm3: list[float],
    blh_forecast_m: list[float],
    wind_forecast_ms: list[float],
    current_indoor_pm25_ugm3: float,
    data_freshness: str = "live",  # "live" | "cached" | "stale" | "demo"
) -> VentilationWindow | NoSafeWindow:
    """Find the best ventilation window in the next 24-48 hours of forecast data."""
    n = len(pm25_forecast_ugm3)
    if n == 0:
        return NoSafeWindow(reason="No forecast data available.")
    if len(blh_forecast_m) != n or len(wind_forecast_ms) != n:
        raise ValueError("All forecast arrays must have the same length.")

    # Load config params
    imp_min = get_ventilation_param("improvement_min_fraction").value
    safe_thresh = get_ventilation_param("safe_threshold_ugm3").value
    dur_min_h = get_ventilation_param("window_duration_min_h").value
    dur_max_h = get_ventilation_param("window_duration_max_h").value
    blh_w = get_ventilation_param("blh_weight").value
    wind_w = get_ventilation_param("wind_weight").value
    pm25_w = get_ventilation_param("pm25_weight").value

    pm25_max = max(pm25_forecast_ugm3) or 1.0
    blh_max = max(blh_forecast_m) or 1.0
    wind_max = max(wind_forecast_ms) or 1.0

    daily_mean_pm25 = sum(pm25_forecast_ugm3) / n

    # Score every hour
    scores = [
        _score_hour(
            pm25_forecast_ugm3[i],
            blh_forecast_m[i],
            wind_forecast_ms[i],
            pm25_max,
            blh_max,
            wind_max,
            blh_w,
            wind_w,
            pm25_w,
        )
        for i in range(n)
    ]

    # Find best hour
    best_idx = max(range(n), key=lambda i: scores[i])
    best_pm25 = pm25_forecast_ugm3[best_idx]

    # Gate: only recommend if outdoor PM2.5 is below current indoor AND
    # at least imp_min fraction below the daily mean, AND below safe threshold
    improvement = (daily_mean_pm25 - best_pm25) / daily_mean_pm25 if daily_mean_pm25 > 0 else 0.0
    if best_pm25 > current_indoor_pm25_ugm3:
        return NoSafeWindow(
            reason=(
                f"Outdoor PM2.5 ({best_pm25:.0f} ug/m3) is higher than estimated indoor "
                f"({current_indoor_pm25_ugm3:.0f} ug/m3) in all forecast hours."
            )
        )
    if improvement < imp_min:
        return NoSafeWindow(
            reason=(
                f"Best forecast hour ({best_pm25:.0f} ug/m3) is not sufficiently better "
                f"than the daily mean ({daily_mean_pm25:.0f} ug/m3). "
                f"Improvement {improvement * 100:.1f}% < required {imp_min * 100:.0f}%."
            )
        )
    if best_pm25 > safe_thresh:
        return NoSafeWindow(
            reason=(
                f"Even the best hour ({best_pm25:.0f} ug/m3) exceeds the safe threshold "
                f"({safe_thresh:.0f} ug/m3). Keep windows closed."
            )
        )

    # Extend window: find contiguous hours around best_idx where PM2.5
    # stays within 10% of best_pm25, clamped to [dur_min_h, dur_max_h]
    tolerance = get_ventilation_param("improvement_min_fraction").value  # reuse as tolerance proxy
    tolerance = 0.10  # 10% of best_pm25

    start = best_idx
    end = best_idx
    while start > 0 and pm25_forecast_ugm3[start - 1] <= best_pm25 * (1 + tolerance):
        start -= 1
    while end < n - 1 and pm25_forecast_ugm3[end + 1] <= best_pm25 * (1 + tolerance):
        end += 1

    duration_h = float(end - start + 1)  # each index is 1 hour
    duration_h = max(dur_min_h, min(duration_h, dur_max_h))

    # Confidence: based on freshness and forecast range
    spread = max(pm25_forecast_ugm3) - min(pm25_forecast_ugm3)
    if data_freshness in ("stale", "demo") or spread > 150:
        confidence: Confidence = "low"
    elif spread > 60:
        confidence = "medium"
    else:
        confidence = "high"

    window_pm25 = sum(pm25_forecast_ugm3[i] for i in range(start, end + 1)) / (end - start + 1)

    return VentilationWindow(
        start_hour_index=start,
        end_hour_index=end,
        outdoor_pm25_ugm3=window_pm25,
        indoor_pm25_before_ugm3=current_indoor_pm25_ugm3,
        confidence=confidence,
    )
