"""Ventilation window endpoint."""

from fastapi import APIRouter

from app.api.schemas import VentilationRequest, VentilationResponse
from app.core.settings import settings
from app.data.open_meteo import get_air_quality, get_weather_forecast
from app.engine.ventilation import VentilationWindow, find_ventilation_window

router = APIRouter()


@router.post("/window", response_model=VentilationResponse)
async def ventilation_window(req: VentilationRequest):
    aq = await get_air_quality(req.location.lat, req.location.lon, demo_mode=settings.demo_mode)
    wx = await get_weather_forecast(
        req.location.lat, req.location.lon, demo_mode=settings.demo_mode
    )

    aq_data = aq.data
    wx_data = wx.data

    pm25 = aq_data.get("hourly_air_quality", aq_data.get("hourly", {})).get("pm2_5", [])
    blh = wx_data.get("hourly_weather", wx_data.get("hourly", {})).get("boundary_layer_height", [])
    wind = wx_data.get("hourly_weather", wx_data.get("hourly", {})).get("wind_speed_10m", [])

    result = find_ventilation_window(
        pm25_forecast_ugm3=[float(x) for x in pm25],
        blh_forecast_m=[float(x) for x in blh],
        wind_forecast_ms=[float(x) for x in wind],
        current_indoor_pm25_ugm3=req.current_indoor_pm25_ugm3,
        data_freshness=aq.freshness_label,
    )

    if isinstance(result, VentilationWindow):
        return VentilationResponse(
            has_window=True,
            start_hour_index=result.start_hour_index,
            end_hour_index=result.end_hour_index,
            outdoor_pm25_ugm3=result.outdoor_pm25_ugm3,
            confidence=result.confidence,
            caveat=result.caveat,
            formula=result.formula,
            freshness=aq.freshness_label,
        )
    else:
        return VentilationResponse(
            has_window=False,
            reason=result.reason,
            caveat=result.caveat,
            freshness=aq.freshness_label,
        )
