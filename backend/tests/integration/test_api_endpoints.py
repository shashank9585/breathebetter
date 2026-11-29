"""Integration tests for all Phase 1 FastAPI endpoints."""

from starlette.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_ready():
    resp = client.get("/ready")
    assert resp.status_code == 200
    assert "status" in resp.json()


def test_air_current_demo():
    payload = {"location": {"lat": 28.63, "lon": 77.22}}
    resp = client.post("/api/v1/air/current", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "pm25_ugm3" in data
    assert "freshness" in data


def test_air_forecast_demo():
    payload = {"location": {"lat": 28.63, "lon": 77.22}}
    resp = client.post("/api/v1/air/forecast", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "pm25_forecast" in data
    assert len(data["pm25_forecast"]) > 0
    assert len(data["time"]) == len(data["pm25_forecast"])


def test_dose_compute():
    payload = {
        "location": {"lat": 28.63, "lon": 77.22},
        "age_band": "adult_18_59",
        "schedule": [
            {
                "microenv": "home_closed",
                "duration_h": 16.0,
                "outdoor_pm25_ugm3": 200.0,
                "home_state": "leaky_closed",
                "room_length_m": 4.0,
                "room_width_m": 3.0,
                "room_height_m": 2.7,
            },
            {
                "microenv": "transit_two_wheeler",
                "duration_h": 1.0,
                "outdoor_pm25_ugm3": 250.0,
            },
        ],
    }
    resp = client.post("/api/v1/dose/compute", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["low_ug"] <= data["central_ug"] <= data["high_ug"]
    assert "microenv_share" in data
    assert "dose_per_hour_ranking" in data


def test_ventilation_window():
    payload = {
        "location": {"lat": 28.63, "lon": 77.22},
        "current_indoor_pm25_ugm3": 150.0,
    }
    resp = client.post("/api/v1/ventilation/window", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "has_window" in data
    assert "caveat" in data


def test_swap_transport():
    payload = {
        "swap_type": "two_wheeler_to_metro",
        "age_band": "adult_18_59",
        "distance_km": 15.0,
        "travel_time_h": 0.75,
        "outdoor_pm25_ugm3": 220.0,
    }
    resp = client.post("/api/v1/swaps/evaluate", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "exposure_delta_central_ug" in data
    assert "co2_delta_central_kg" in data
    assert len(data["explanation_flags"]) > 0


def test_swap_indoor():
    payload = {
        "swap_type": "incense_off",
        "age_band": "adult_18_59",
        "duration_h": 2.0,
        "outdoor_pm25_ugm3": 200.0,
    }
    resp = client.post("/api/v1/swaps/evaluate", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "exposure_delta_central_ug" in data
    assert data["co2_delta_central_kg"] == 0.0


def test_iaq_plan():
    payload = {
        "outdoor_pm25_ugm3": 250.0,
        "room_length_m": 4.0,
        "room_width_m": 3.0,
        "room_height_m": 2.7,
        "existing_purifier_cadr_m3_per_h": 0.0,
        "indoor_source_ugph": 0.0,
        "home_state": "leaky_closed",
    }
    resp = client.post("/api/v1/iaq/plan", json=payload)
    assert resp.status_code == 200
    tiers = resp.json()
    assert len(tiers) >= 4
    for t in tiers:
        assert "tier" in t
        assert "ach_computed" in t
        assert "indoor_pm25_central_ugm3" in t


def test_community_impact():
    payload = {
        "habits": ["no_idling", "school_carpool"],
        "num_flats": 80,
    }
    resp = client.post("/api/v1/community/impact", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["co2_reduction_low_kg_per_day"] <= data["co2_reduction_central_kg_per_day"]
    assert len(data["assumptions"]) > 0


def test_methodology():
    resp = client.get("/api/v1/methodology")
    assert resp.status_code == 200
    data = resp.json()
    assert "parameters" in data
    assert "inhalation_rates" in data["parameters"]


def test_security_headers_present():
    resp = client.get("/health")
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"


def test_body_size_limit():
    huge_data = {"location": {"lat": 28.63, "lon": 77.22}, "extra": "x" * 40000}
    # extra is forbidden by schema anyway, but let's test 413 or 422
    resp = client.post("/api/v1/air/current", json=huge_data)
    assert resp.status_code in (413, 422)


def test_unknown_fields_rejected():
    payload = {"location": {"lat": 28.63, "lon": 77.22}, "unexpected_field": 123}
    resp = client.post("/api/v1/air/current", json=payload)
    assert resp.status_code == 422
