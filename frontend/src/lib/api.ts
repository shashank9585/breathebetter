import {
  HouseholdProfile,
  DoseResult,
  VentilationResult,
  IAQTier,
  SwapResult,
  CoachingPlan,
  AirForecast,
} from '../types';

const API_BASE = '/api/v1';

export async function fetchCurrentAir(lat: number, lon: number) {
  const res = await fetch(`${API_BASE}/air/current`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ location: { lat, lon } }),
  });
  if (!res.ok) throw new Error('Failed to fetch current air quality');
  return res.json();
}

export async function fetchAirForecast(lat: number, lon: number): Promise<AirForecast> {
  const res = await fetch(`${API_BASE}/air/forecast`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ location: { lat, lon } }),
  });
  if (!res.ok) throw new Error('Failed to fetch forecast');
  return res.json();
}

export async function computeDose(
  lat: number,
  lon: number,
  profile: HouseholdProfile,
  outdoorPm25: number,
  memberIndex = 0
): Promise<DoseResult> {
  const member = profile.members[memberIndex];
  if (!member) throw new Error('Select a household member before computing dose');
  const transitMode = {
    two_wheeler: 'transit_two_wheeler',
    car_solo: 'transit_car',
    car_carpool: 'transit_car',
    metro: 'transit_metro',
    bus: 'transit_bus',
    bicycle: 'outdoor_walk',
    walk: 'outdoor_walk',
  }[profile.commute_mode];
  const schedule = [
    {
      microenv: 'home_closed',
      duration_h: Math.max(0, 24 - profile.commute_time_h * 2 - 8),
      outdoor_pm25_ugm3: outdoorPm25,
      home_state: profile.home_state,
      room_length_m: profile.room_length_m,
      room_width_m: profile.room_width_m,
      room_height_m: profile.room_height_m,
      cadr_m3_per_h: profile.has_purifier ? profile.purifier_cadr_m3_per_h : 0,
    },
    {
      microenv: transitMode,
      duration_h: profile.commute_time_h * 2,
      outdoor_pm25_ugm3: outdoorPm25 * 1.2,
    },
    {
      microenv: 'school_or_office',
      duration_h: 8.0,
      outdoor_pm25_ugm3: outdoorPm25,
    },
  ];

  const res = await fetch(`${API_BASE}/dose/compute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      location: { lat, lon },
      age_band: member.age_band,
      schedule,
    }),
  });
  if (!res.ok) throw new Error('Failed to compute dose');
  return res.json();
}

export async function fetchVentilationWindow(
  lat: number,
  lon: number,
  indoorPm25: number
): Promise<VentilationResult> {
  const res = await fetch(`${API_BASE}/ventilation/window`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      location: { lat, lon },
      current_indoor_pm25_ugm3: indoorPm25,
    }),
  });
  if (!res.ok) throw new Error('Failed to fetch ventilation window');
  return res.json();
}

export async function fetchIAQPlan(
  outdoorPm25: number,
  profile: HouseholdProfile
): Promise<IAQTier[]> {
  const res = await fetch(`${API_BASE}/iaq/plan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      outdoor_pm25_ugm3: outdoorPm25,
      room_length_m: profile.room_length_m,
      room_width_m: profile.room_width_m,
      room_height_m: profile.room_height_m,
      existing_purifier_cadr_m3_per_h: profile.has_purifier ? profile.purifier_cadr_m3_per_h : 0,
      home_state: profile.home_state,
    }),
  });
  if (!res.ok) throw new Error('Failed to fetch IAQ plan');
  return res.json();
}

export async function evaluateSwap(
  swapType: string,
  profile: HouseholdProfile,
  outdoorPm25: number,
  memberIndex = 0
): Promise<SwapResult> {
  const member = profile.members[memberIndex];
  if (!member) throw new Error('Select a household member before evaluating a routine swap');
  const res = await fetch(`${API_BASE}/swaps/evaluate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      swap_type: swapType,
      age_band: member.age_band,
      distance_km: profile.commute_distance_km,
      travel_time_h: profile.commute_time_h,
      outdoor_pm25_ugm3: outdoorPm25,
      duration_h: 2.0,
      room_length_m: profile.room_length_m,
      room_width_m: profile.room_width_m,
      room_height_m: profile.room_height_m,
    }),
  });
  if (!res.ok) throw new Error('Failed to evaluate swap');
  return res.json();
}

export async function fetchCoachingPlan(
  lat: number,
  lon: number,
  profile: HouseholdProfile,
  userNotes: string,
  rwaName: string
): Promise<{ plan: CoachingPlan; source: 'llm' | 'fallback' }> {
  const res = await fetch(`${API_BASE}/plan/coach`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      location: { lat, lon },
      household_profile: profile,
      user_notes: userNotes,
      rwa_name: rwaName,
      language: profile.language,
    }),
  });
  if (!res.ok) throw new Error('Failed to fetch coaching plan');
  return res.json();
}

export async function fetchMethodology() {
  const res = await fetch(`${API_BASE}/methodology`);
  if (!res.ok) throw new Error('Failed to fetch methodology');
  return res.json();
}
