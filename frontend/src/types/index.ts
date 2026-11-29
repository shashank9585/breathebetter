export type AgeBand =
  | 'infant_0_2'
  | 'child_3_6'
  | 'child_7_12'
  | 'teen_13_17'
  | 'adult_18_59'
  | 'senior_60_plus';

export type CommuteMode =
  | 'two_wheeler'
  | 'car_solo'
  | 'car_carpool'
  | 'metro'
  | 'bus'
  | 'bicycle'
  | 'walk';

export type BudgetTier = 'tier0' | 'tier1' | 'tier1_5' | 'tier2' | 'tier3';

export type Language = 'en' | 'hi' | 'hinglish';

export interface HouseholdMember {
  age_band: AgeBand;
  health_flags: string[];
}

export interface HouseholdProfile {
  members: HouseholdMember[];
  commute_mode: CommuteMode;
  commute_distance_km: number;
  commute_time_h: number;
  budget_tier: BudgetTier;
  room_length_m: number;
  room_width_m: number;
  room_height_m: number;
  has_purifier: boolean;
  purifier_cadr_m3_per_h: number;
  indoor_sources: string[];
  home_state: 'leaky_closed' | 'sealed' | 'windows_open';
  language: Language;
}

export interface DoseResult {
  low_ug: number;
  central_ug: number;
  high_ug: number;
  per_kg_low: number;
  per_kg_central: number;
  per_kg_high: number;
  microenv_share: Record<string, number>;
  dose_per_hour_ranking: [string, number][];
  formula: string;
  source: string;
  freshness: string;
}

export interface AirForecast {
  time: string[];
  pm25_forecast: number[];
  blh_forecast: number[];
  wind_forecast: number[];
  source: string;
  freshness: string;
}

export interface VentilationResult {
  has_window: boolean;
  start_hour_index?: number;
  end_hour_index?: number;
  outdoor_pm25_ugm3?: number;
  confidence?: string;
  reason?: string;
  caveat: string;
  formula?: string;
  freshness: string;
}

export interface IAQTier {
  tier: string;
  label: string;
  cost_inr_approx: string;
  description: string;
  actions: string[];
  cadr_m3_per_h: number;
  ach_computed: number;
  indoor_pm25_low_ugm3: number;
  indoor_pm25_central_ugm3: number;
  indoor_pm25_high_ugm3: number;
  formula_note: string;
}

export interface SwapResult {
  swap_type: string;
  exposure_delta_low_ug: number;
  exposure_delta_central_ug: number;
  exposure_delta_high_ug: number;
  exposure_pct_central: number;
  co2_delta_low_kg: number;
  co2_delta_central_kg: number;
  co2_delta_high_kg: number;
  explanation_flags: string[];
  description: string;
}

export interface CoachingPlan {
  summary: string;
  schedule: Array<{
    time_block: string;
    action: string;
    why: string;
  }>;
  indoor_tips: string[];
  swap_explanations: Array<{
    swap_name: string;
    exposure_impact: string;
    emissions_impact: string;
    divergence_note?: string;
  }>;
  caution_note: string;
  rwa_message: string;
}
