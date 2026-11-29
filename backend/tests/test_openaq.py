from datetime import UTC, datetime

import httpx
import respx

from app.core.settings import settings
from app.data import cpcb_openaq
from app.data.cache import CircuitBreaker, TTLCache


async def test_ground_station_client_reads_latest_pm25_sensor_values(monkeypatch):
    observed_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    monkeypatch.setattr(settings, "openaq_api_key", "test-key")
    monkeypatch.setattr(cpcb_openaq, "_cache", TTLCache(ttl_seconds=900))
    monkeypatch.setattr(cpcb_openaq, "_cb", CircuitBreaker())

    location = {
        "id": 123,
        "name": "Central Delhi",
        "provider": {"name": "Example provider"},
        "licenses": [
            {"name": "Open license", "attribution": {"name": "Example source"}}
        ],
        "coordinates": {"latitude": 28.63, "longitude": 77.22},
        "sensors": [
            {"id": 11, "parameter": {"id": 2, "name": "pm25"}},
            {"id": 12, "parameter": {"id": 1, "name": "pm10"}},
        ],
    }
    latest = {
        "results": [
            {
                "sensorsId": 11,
                "value": 54.2,
                "datetime": {"utc": observed_at},
                "coordinates": {"latitude": 28.63, "longitude": 77.22},
            },
            {
                "sensorsId": 12,
                "value": 91.0,
                "datetime": {"utc": observed_at},
                "coordinates": {"latitude": 28.63, "longitude": 77.22},
            },
        ]
    }

    with respx.mock() as router:
        router.get("https://api.openaq.org/v3/locations").mock(
            return_value=httpx.Response(200, json={"results": [location]})
        )
        router.get("https://api.openaq.org/v3/locations/123/latest").mock(
            return_value=httpx.Response(200, json=latest)
        )
        result = await cpcb_openaq.get_ground_stations(28.63, 77.22)

    assert len(result.data) == 1
    assert result.data[0]["pm25"] == 54.2
    assert result.data[0]["observed_at"] == observed_at.replace("Z", "+00:00")
    assert result.data[0]["provider"] == "Example provider"
    assert result.data[0]["attribution"] == "Example source"
    assert all(call.request.headers["X-API-Key"] == "test-key" for call in router.calls)


async def test_ground_station_client_skips_old_latest_measurements(monkeypatch):
    monkeypatch.setattr(settings, "openaq_api_key", "test-key")
    monkeypatch.setattr(cpcb_openaq, "_cache", TTLCache(ttl_seconds=900))
    monkeypatch.setattr(cpcb_openaq, "_cb", CircuitBreaker())
    old_timestamp = "2020-01-01T00:00:00Z"

    with respx.mock() as router:
        router.get("https://api.openaq.org/v3/locations").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "id": 456,
                            "name": "Old station",
                            "coordinates": {"latitude": 28.63, "longitude": 77.22},
                            "sensors": [{"id": 44, "parameter": {"id": 2}}],
                        }
                    ]
                },
            )
        )
        router.get("https://api.openaq.org/v3/locations/456/latest").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "sensorsId": 44,
                            "value": 75,
                            "datetime": {"utc": old_timestamp},
                        }
                    ]
                },
            )
        )
        result = await cpcb_openaq.get_ground_stations(28.63, 77.22)

    assert result.data == []
