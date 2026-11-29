"""Air quality endpoints."""

from fastapi import APIRouter

from app.api.schemas import (
    AirCurrentRequest,
    AirCurrentResponse,
    AirForecastRequest,
    AirForecastResponse,
)
from app.core.settings import settings
from app.data.open_meteo import get_air_quality, get_weather_forecast

router = APIRouter()


@router.post("/current", response_model=AirCurrentResponse)
async def air_current(req: AirCurrentRequest):
    result = await get_air_quality(req.location.lat, req.location.lon, demo_mode=settings.demo_mode)
    data = result.data
    if "current" in data:
        pm25 = float(data["current"].get("pm2_5", 0.0))
    elif "hourly" in data and "pm2_5" in data["hourly"]:
        pm25 = float(data["hourly"]["pm2_5"][0]) if data["hourly"]["pm2_5"] else 0.0
    elif "hourly_air_quality" in data and "pm2_5" in data["hourly_air_quality"]:
        pm25 = (
            float(data["hourly_air_quality"]["pm2_5"][0])
            if data["hourly_air_quality"]["pm2_5"]
            else 0.0
        )
    else:
        pm25 = 0.0

    return AirCurrentResponse(
        pm25_ugm3=pm25,
        source=result.source,
        freshness=result.freshness_label,
        is_stale=result.is_stale,
    )


@router.post("/forecast", response_model=AirForecastResponse)
async def air_forecast(req: AirForecastRequest):
    aq = await get_air_quality(req.location.lat, req.location.lon, demo_mode=settings.demo_mode)
    wx = await get_weather_forecast(
        req.location.lat, req.location.lon, demo_mode=settings.demo_mode
    )
    aq_data = aq.data
    wx_data = wx.data

    pm25 = aq_data.get("hourly_air_quality", aq_data.get("hourly", {})).get("pm2_5", [])
    blh = wx_data.get("hourly_weather", wx_data.get("hourly", {})).get("boundary_layer_height", [])
    wind = wx_data.get("hourly_weather", wx_data.get("hourly", {})).get("wind_speed_10m", [])

    return AirForecastResponse(
        time=[
            str(value)
            for value in aq_data.get("hourly_air_quality", aq_data.get("hourly", {})).get(
                "time", []
            )
        ],
        pm25_forecast=[float(x) for x in pm25],
        blh_forecast=[float(x) for x in blh],
        wind_forecast=[float(x) for x in wind],
        source=aq.source,
        freshness=aq.freshness_label,
    )
