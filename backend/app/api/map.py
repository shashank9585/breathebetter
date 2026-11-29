"""Spatial map endpoints: returns IDW interpolated PM2.5 grid with honesty labels."""

from datetime import UTC, datetime

from fastapi import APIRouter

from app.core.settings import settings
from app.data.cpcb_openaq import get_ground_stations
from app.data.firms import get_firms_hotspots
from app.engine.interpolation import Point, generate_city_grid

router = APIRouter()

# Illustrative Delhi NCR coordinates and values used only in demo mode.
DELHI_STATIONS = [
    Point(lat=28.636, lon=77.224, pm25_ugm3=285.0, name="Connaught Place", station_id="CP_01"),
    Point(lat=28.580, lon=77.234, pm25_ugm3=310.0, name="JLN Stadium", station_id="JLN_02"),
    Point(lat=28.531, lon=77.271, pm25_ugm3=340.0, name="Okhla Phase 2", station_id="OKH_03"),
    Point(lat=28.710, lon=77.165, pm25_ugm3=360.0, name="Jahangirpuri", station_id="JPR_04"),
    Point(lat=28.570, lon=77.120, pm25_ugm3=240.0, name="IGI Airport T3", station_id="IGI_05"),
    Point(lat=28.650, lon=77.315, pm25_ugm3=370.0, name="Anand Vihar", station_id="ANV_06"),
    Point(lat=28.460, lon=77.030, pm25_ugm3=290.0, name="Gurugram Sector 51", station_id="GGN_07"),
    Point(lat=28.570, lon=77.320, pm25_ugm3=325.0, name="Noida Sector 62", station_id="NOI_08"),
]


@router.get("/grid")
async def get_interpolated_grid(lat: float = 28.63, lon: float = 77.22):
    # Delhi NCR approximate bounding box
    bbox = (28.45, 77.00, 28.75, 77.35)
    if settings.demo_mode:
        station_rows = [
            {
                "id": point.station_id,
                "name": point.name,
                "lat": point.lat,
                "lon": point.lon,
                "pm25_ugm3": point.pm25_ugm3,
                "observed_at": None,
                "is_stale": False,
                "provider": None,
                "license": None,
                "attribution": None,
            }
            for point in DELHI_STATIONS
        ]
        interpolation_points = list(DELHI_STATIONS)
        source = "Synthetic Delhi demo values (not live monitoring data)"
        freshness = "demo"
        data_status = "demo"
        fetched_at = None
    else:
        live = await get_ground_stations(lat=lat, lon=lon, radius_m=35000)
        min_lat, min_lon, max_lat, max_lon = bbox
        station_rows = []
        interpolation_points = []
        for index, station in enumerate(live.data[:20]):
            coordinates = station.get("coordinates") or {}
            try:
                pm25_value = float(station["pm25"])
                station_lat = float(coordinates["latitude"])
                station_lon = float(coordinates["longitude"])
            except (KeyError, TypeError, ValueError):
                continue
            if (
                not 0 <= pm25_value <= 2000
                or not (min_lat <= station_lat <= max_lat and min_lon <= station_lon <= max_lon)
            ):
                continue
            is_stale = bool(station.get("is_stale", False))
            station_id = str(station.get("id") or f"OA_{index + 1}")
            station_rows.append(
                {
                    "id": station_id,
                    "name": str(station.get("name") or f"OpenAQ {index + 1}"),
                    "lat": station_lat,
                    "lon": station_lon,
                    "pm25_ugm3": pm25_value,
                    "observed_at": station.get("observed_at"),
                    "is_stale": is_stale,
                    "provider": station.get("provider"),
                    "license": station.get("license"),
                    "attribution": station.get("attribution"),
                }
            )
            if not is_stale:
                interpolation_points.append(
                    Point(
                        lat=station_lat,
                        lon=station_lon,
                        pm25_ugm3=pm25_value,
                        name=station_rows[-1]["name"],
                        station_id=station_id,
                    )
                )

        if live.source == "unavailable":
            source = "OpenAQ unavailable: configure OPENAQ_API_KEY"
            freshness = "unavailable"
            data_status = "unavailable"
        elif live.source in {"error", "circuit_open"} and not station_rows:
            source = "OpenAQ request failed; no synthetic readings substituted"
            freshness = "unavailable"
            data_status = "unavailable"
        elif any(not station["is_stale"] for station in station_rows):
            source = "OpenAQ station measurements"
            freshness = live.freshness_label
            data_status = "live"
        elif station_rows:
            source = "OpenAQ station measurements (all readings older than 24 hours)"
            freshness = "stale"
            data_status = "stale"
        else:
            source = "OpenAQ: no Delhi NCR PM2.5 station readings found"
            freshness = "unavailable"
            data_status = "no_data"
        fetched_at = (
            datetime.fromtimestamp(live.fetched_at, UTC).isoformat() if live.fetched_at else None
        )

    cells = (
        generate_city_grid(
            bbox,
            interpolation_points,
            grid_size=8,
            power=2.0,
            max_distance_km=6.0,
        )
        if interpolation_points
        else []
    )
    observed_times = [
        station["observed_at"] for station in station_rows if station["observed_at"]
    ]

    return {
        "label": "Interpolated estimate",
        "method": "Inverse Distance Weighting (IDW, power=2.0)",
        "source": source,
        "freshness": freshness,
        "data_status": data_status,
        "timestamp": max(observed_times) if observed_times else None,
        "fetched_at": fetched_at,
        "bounding_box": {
            "min_lat": bbox[0],
            "min_lon": bbox[1],
            "max_lat": bbox[2],
            "max_lon": bbox[3],
        },
        "stations": station_rows,
        "grid": [
            {
                "lat": c.lat,
                "lon": c.lon,
                "pm25_ugm3": c.pm25_ugm3,
                "distance_to_nearest_station_km": c.distance_to_nearest_station_km,
                "nearest_station_id": c.nearest_station_id,
                "is_extrapolated": c.is_extrapolated,
                "category": c.category,
            }
            for c in cells
        ],
        "honesty_notice": "Cells farther than 6 km from monitoring stations are marked extrapolated.",
    }


@router.get("/fires")
async def get_fire_hotspots():
    bbox = (77.00, 28.45, 77.35, 28.75)
    hotspots = await get_firms_hotspots(bbox)
    return {
        "source": "NASA FIRMS" if hotspots else "NASA FIRMS unavailable",
        "hotspots": hotspots,
        "honesty_notice": (
            "Fire hotspots indicate thermal detections, not measured PM2.5 contributions."
        ),
    }
