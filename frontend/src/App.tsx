import React, { lazy, Suspense, useState, useEffect } from 'react';
import { Navbar } from './components/Navbar';
import { DataFreshnessBadge } from './components/DataFreshnessBadge';
import { VentilationBanner } from './components/VentilationBanner';
import { DoseCard } from './components/DoseCard';
import { RoutineSwapper } from './components/RoutineSwapper';
import { IAQLadder } from './components/IAQLadder';
import { CoachingPlanView } from './components/CoachingPlanView';
import { OnboardingModal } from './components/OnboardingModal';
import { ShowTheMathModal } from './components/ShowTheMathModal';
import { LimitationsModal } from './components/LimitationsModal';
const HeatMapModal = lazy(() =>
  import('./components/HeatMapModal').then((module) => ({ default: module.HeatMapModal }))
);
const ForecastChart = lazy(() =>
  import('./components/ForecastChart').then((module) => ({ default: module.ForecastChart }))
);
const RouteComparisonModal = lazy(() =>
  import('./components/RouteComparisonModal').then((module) => ({ default: module.RouteComparisonModal }))
);
const RwaShareModal = lazy(() =>
  import('./components/RwaShareModal').then((module) => ({ default: module.RwaShareModal }))
);
const EvalDashboardModal = lazy(() =>
  import('./components/EvalDashboardModal').then((module) => ({ default: module.EvalDashboardModal }))
);
import {
  HouseholdProfile,
  DoseResult,
  VentilationResult,
  IAQTier,
  CoachingPlan,
  Language,
} from './types';
import {
  fetchCurrentAir,
  fetchAirForecast,
  computeDose,
  fetchVentilationWindow,
  fetchIAQPlan,
  fetchCoachingPlan,
} from './lib/api';

const DEMO_PROFILE: HouseholdProfile = {
  members: [
    { age_band: 'adult_18_59', health_flags: ['none'] },
    { age_band: 'child_3_6', health_flags: ['asthma'] },
    { age_band: 'senior_60_plus', health_flags: ['none'] },
    { age_band: 'adult_18_59', health_flags: ['none'] },
  ],
  commute_mode: 'two_wheeler',
  commute_distance_km: 12.0,
  commute_time_h: 0.5,
  budget_tier: 'tier2',
  room_length_m: 4.0,
  room_width_m: 3.0,
  room_height_m: 2.7,
  has_purifier: false,
  purifier_cadr_m3_per_h: 0,
  indoor_sources: ['none'],
  home_state: 'leaky_closed',
  language: 'en',
};

export const App: React.FC = () => {
  const [lat] = useState<number>(28.63);
  const [lon] = useState<number>(77.22);

  const [profile, setProfile] = useState<HouseholdProfile>(() => {
    const saved = localStorage.getItem('bb_household_profile');
    if (saved) {
      try {
        return JSON.parse(saved);
      } catch (e) {
        // ignore
      }
    }
    return DEMO_PROFILE;
  });

  const [language, setLanguage] = useState<Language>(profile.language || 'en');

  useEffect(() => {
    document.documentElement.lang =
      language === 'hi' ? 'hi' : language === 'hinglish' ? 'en-IN' : 'en';
  }, [language]);

  // Modals
  const [showProfileModal, setShowProfileModal] = useState<boolean>(false);
  const [showMathModal, setShowMathModal] = useState<boolean>(false);
  const [showLimitationsModal, setShowLimitationsModal] = useState<boolean>(false);
  const [showMapModal, setShowMapModal] = useState<boolean>(false);
  const [showRoutesModal, setShowRoutesModal] = useState<boolean>(false);
  const [showRwaModal, setShowRwaModal] = useState<boolean>(false);
  const [showEvalModal, setShowEvalModal] = useState<boolean>(false);

  // Data states
  const [currentPm25, setCurrentPm25] = useState<number | null>(null);
  const [freshness, setFreshness] = useState<string>('unknown');
  const [source, setSource] = useState<string>('unavailable');
  const [forecastSeries, setForecastSeries] = useState<number[]>([]);
  const [forecastTimes, setForecastTimes] = useState<string[]>([]);
  const [forecastFreshness, setForecastFreshness] = useState('unknown');
  const [dose, setDose] = useState<DoseResult | null>(null);
  const [ventilation, setVentilation] = useState<VentilationResult | null>(null);
  const [iaqTiers, setIaqTiers] = useState<IAQTier[]>([]);
  const [coachPlan, setCoachPlan] = useState<CoachingPlan | null>(null);
  const [coachSource, setCoachSource] = useState<'llm' | 'fallback'>('fallback');
  const [selectedMemberIndex, setSelectedMemberIndex] = useState(0);
  const [loadingData, setLoadingData] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [refreshKey, setRefreshKey] = useState(0);
  const activeMemberIndex = Math.min(
    selectedMemberIndex,
    Math.max(0, profile.members.length - 1)
  );
  const [showConsent, setShowConsent] = useState<boolean>(
    () => localStorage.getItem('bb_consent') !== 'accepted'
  );

  const acceptConsent = () => {
    localStorage.setItem('bb_consent', 'accepted');
    setShowConsent(false);
  };

  const handleSaveProfile = (newP: HouseholdProfile) => {
    setProfile(newP);
    localStorage.setItem('bb_household_profile', JSON.stringify(newP));
  };

  const handleLoadDemo = () => {
    handleSaveProfile(DEMO_PROFILE);
  };

  const handleLanguageChange = (lang: Language) => {
    setLanguage(lang);
    const updated = { ...profile, language: lang };
    handleSaveProfile(updated);
  };

  useEffect(() => {
    let isMounted = true;

    async function loadData() {
      setLoadingData(true);
      setLoadError('');
      setCurrentPm25(null);
      setFreshness('unknown');
      setSource('unavailable');
      setForecastSeries([]);
      setForecastTimes([]);
      setForecastFreshness('unknown');
      setDose(null);
      setVentilation(null);
      setIaqTiers([]);
      setCoachPlan(null);
      try {
        const air = await fetchCurrentAir(lat, lon);
        if (!isMounted) return;
        const pm25 = typeof air.pm25_ugm3 === 'number'
          ? air.pm25_ugm3
          : 0;
        setCurrentPm25(pm25);
        setFreshness(air.freshness || 'unknown');
        setSource(air.source || 'unknown');

        const results = await Promise.allSettled([
          fetchAirForecast(lat, lon),
          computeDose(lat, lon, profile, pm25, activeMemberIndex),
          fetchVentilationWindow(lat, lon, pm25 * 0.7),
          fetchIAQPlan(pm25, profile),
          fetchCoachingPlan(lat, lon, profile, '', 'Palm Greens RWA'),
        ] as const);
        if (!isMounted) return;

        const failures: string[] = [];
        const [fc, doseRes, ventRes, iaq, coach] = results;
        if (fc.status === 'fulfilled') {
          setForecastSeries(fc.value.pm25_forecast || []);
          setForecastTimes(fc.value.time || []);
          setForecastFreshness(fc.value.freshness || 'unknown');
        }
        else failures.push('forecast');
        if (doseRes.status === 'fulfilled') setDose(doseRes.value);
        else failures.push('dose estimate');
        if (ventRes.status === 'fulfilled') setVentilation(ventRes.value);
        else failures.push('ventilation advice');
        if (iaq.status === 'fulfilled') setIaqTiers(iaq.value);
        else failures.push('indoor-air plan');
        if (coach.status === 'fulfilled') {
          setCoachPlan(coach.value.plan);
          setCoachSource(coach.value.source);
        } else failures.push('coaching plan');
        if (failures.length) {
          setLoadError(`Some dashboard data could not be loaded: ${failures.join(', ')}.`);
        }
      } catch (err) {
        const message = err instanceof Error ? err.message : 'Unknown request error';
        setLoadError(`Current air data could not be loaded: ${message}`);
        console.error('Failed to load current air data:', err);
      } finally {
        if (isMounted) setLoadingData(false);
      }
    }

    loadData();
    return () => {
      isMounted = false;
    };
  }, [lat, lon, profile, language, activeMemberIndex, refreshKey]);

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col antialiased selection:bg-brand-500 selection:text-white">
      {/* Navigation */}
      <Navbar
        language={language}
        onLanguageChange={handleLanguageChange}
        onOpenProfile={() => setShowProfileModal(true)}
        onOpenMath={() => setShowMathModal(true)}
        onOpenLimitations={() => setShowLimitationsModal(true)}
        onOpenMap={() => setShowMapModal(true)}
        onOpenRoutes={() => setShowRoutesModal(true)}
        onOpenRwa={() => setShowRwaModal(true)}
        onOpenEval={() => setShowEvalModal(true)}
        onLoadDemo={handleLoadDemo}
      />

      {/* Main Container */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 py-6 space-y-6">
        {/* Top Status Row */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-white border border-slate-200 p-4 rounded-2xl shadow-xs">
          <div className="flex items-center gap-3">
            <span
              className={`w-2.5 h-2.5 rounded-full ${
                freshness === 'live'
                  ? 'bg-emerald-500 animate-ping'
                  : freshness === 'demo'
                    ? 'bg-purple-500'
                    : freshness === 'stale'
                      ? 'bg-amber-500'
                      : 'bg-slate-400'
              }`}
            />
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-sm font-bold text-slate-900">Delhi / NCR Urban Zone</h2>
                <span className="text-[11px] font-mono text-slate-400">({lat.toFixed(2)}°N, {lon.toFixed(2)}°E)</span>
              </div>
              <p className="text-xs text-slate-500">
                Coarsened to ~1 km for privacy. {freshness === 'demo' ? 'Demo scenario' : 'Outdoor'} PM2.5:{' '}
                <strong className="text-rose-600 font-bold">
                  {currentPm25 === null ? (loadingData ? 'Loading…' : 'Unavailable') : `${currentPm25.toFixed(0)} µg/m³`}
                </strong>
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <button
              onClick={() => setShowMapModal(true)}
              className="text-xs font-semibold px-2.5 py-1 bg-emerald-50 text-emerald-700 border border-emerald-200 rounded-lg hover:bg-emerald-100 transition"
            >
              🗺️ Open Heat Map
            </button>
            <button
              onClick={() => setShowRoutesModal(true)}
              className="text-xs font-semibold px-2.5 py-1 bg-blue-50 text-blue-700 border border-blue-200 rounded-lg hover:bg-blue-100 transition"
            >
              🚴 Clean Route
            </button>
            <DataFreshnessBadge source={source} freshness={freshness} />
          </div>
        </div>

        {loadError && (
          <div role="alert" className="flex flex-col gap-2 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 sm:flex-row sm:items-center sm:justify-between">
            <span>{loadError}</span>
            <button
              type="button"
              onClick={() => setRefreshKey((key) => key + 1)}
              className="shrink-0 rounded-lg border border-amber-300 px-3 py-1.5 text-xs font-bold hover:bg-amber-100"
            >
              Retry dashboard
            </button>
          </div>
        )}

        {/* Ventilation Window Banner */}
        {ventilation && <VentilationBanner ventilation={ventilation} />}

        {/* Core Layout Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-start">
          {/* Left Column: Dose Card & Forecast Curve */}
          <div className="space-y-6">
            {dose && (
              <DoseCard
                dose={dose}
                profile={profile}
                selectedMemberIndex={activeMemberIndex}
                onMemberChange={setSelectedMemberIndex}
                onOpenMath={() => setShowMathModal(true)}
              />
            )}
            <Suspense fallback={<div className="rounded-3xl border border-slate-200 bg-white p-5 text-sm text-slate-500">Loading forecast chart…</div>}>
              <ForecastChart
                pm25Series={forecastSeries}
                times={forecastTimes}
                freshness={forecastFreshness}
                windowStart={ventilation?.has_window ? ventilation.start_hour_index : undefined}
                windowEnd={ventilation?.has_window ? ventilation.end_hour_index : undefined}
              />
            </Suspense>
          </div>

          {/* Right Column: Routine Swapper & AI Coaching Plan */}
          <div className="space-y-6">
            <RoutineSwapper
              profile={profile}
              memberIndex={activeMemberIndex}
              outdoorPm25={currentPm25 ?? 0}
            />
            {coachPlan && <CoachingPlanView plan={coachPlan} source={coachSource} />}
          </div>
        </div>

        {/* Full-width IAQ Budget Ladder */}
        {iaqTiers.length > 0 && (
          <IAQLadder
            tiers={iaqTiers}
            profile={profile}
          />
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-6 text-center text-xs text-slate-500">
        <p className="font-semibold text-slate-700">BreatheBetter — Challenge 6 Urban Air Quality Assistant</p>
        <p className="mt-1">
          Pure deterministic Python compute engine · Privacy by design · Transparent math
        </p>
      </footer>

      {showConsent && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Privacy and medical notice"
          className="fixed inset-x-4 bottom-4 z-[60] mx-auto max-w-2xl rounded-2xl border border-slate-200 bg-white p-4 shadow-2xl"
        >
          <p className="text-sm font-bold text-slate-900">Privacy and medical notice</p>
          <p className="mt-1 text-xs text-slate-600">
            Your profile stays in this browser and location is coarsened before API requests.
            BreatheBetter provides planning estimates, not diagnosis or medical advice.
          </p>
          <button
            type="button"
            onClick={acceptConsent}
            className="mt-3 rounded-xl bg-brand-600 px-4 py-2 text-xs font-bold text-white"
          >
            Accept and continue
          </button>
        </div>
      )}

      {/* Modals */}
      <OnboardingModal
        isOpen={showProfileModal}
        onClose={() => setShowProfileModal(false)}
        profile={profile}
        onSave={handleSaveProfile}
        onLoadDemo={handleLoadDemo}
      />

      <ShowTheMathModal
        isOpen={showMathModal}
        onClose={() => setShowMathModal(false)}
      />

      <LimitationsModal
        isOpen={showLimitationsModal}
        onClose={() => setShowLimitationsModal(false)}
      />

      <Suspense fallback={null}>
        {showMapModal && (
          <HeatMapModal isOpen onClose={() => setShowMapModal(false)} />
        )}
        {showRoutesModal && (
          <RouteComparisonModal
            isOpen
            onClose={() => setShowRoutesModal(false)}
            outdoorPm25={currentPm25 ?? 0}
          />
        )}
        {showRwaModal && (
          <RwaShareModal isOpen onClose={() => setShowRwaModal(false)} />
        )}
        {showEvalModal && (
          <EvalDashboardModal isOpen onClose={() => setShowEvalModal(false)} />
        )}
      </Suspense>
    </div>
  );
};
