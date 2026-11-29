import React from 'react';
import { ArrowUpRight } from 'lucide-react';
import { DoseResult, HouseholdProfile } from '../types';

interface Props {
  dose: DoseResult;
  profile: HouseholdProfile;
  selectedMemberIndex: number;
  onMemberChange: (index: number) => void;
  onOpenMath: () => void;
}

const AGE_LABELS: Record<HouseholdProfile['members'][number]['age_band'], string> = {
  infant_0_2: 'Infant (0–2)',
  child_3_6: 'Child (3–6)',
  child_7_12: 'Child (7–12)',
  teen_13_17: 'Teen (13–17)',
  adult_18_59: 'Adult (18–59)',
  senior_60_plus: 'Senior (60+)',
};

export const DoseCard: React.FC<Props> = ({
  dose,
  profile,
  selectedMemberIndex,
  onMemberChange,
  onOpenMath,
}) => {
  const central = dose.central_ug.toFixed(0);
  const low = dose.low_ug.toFixed(0);
  const high = dose.high_ug.toFixed(0);
  const range = dose.high_ug - dose.low_ug;
  const centralPosition = range > 0
    ? Math.min(100, Math.max(0, ((dose.central_ug - dose.low_ug) / range) * 100))
    : 50;

  // Microenvironment labels
  const meLabels: Record<string, string> = {
    home_closed: 'Home (Closed)',
    home_ventilating: 'Home (Ventilating)',
    home_with_purifier: 'Home (Purifier on)',
    transit_two_wheeler: 'Two-Wheeler Commute',
    transit_car: 'Car Commute',
    transit_metro: 'Metro Commute',
    transit_bus: 'Bus Commute',
    outdoor_walk: 'Outdoor Walk / Run',
    school_or_office: 'Office / School',
  };

  return (
    <div className="bg-white border border-slate-200 rounded-3xl p-5 sm:p-6 shadow-sm">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Personal Impact Shift
          </span>
          <h2 className="text-xl sm:text-2xl font-black text-slate-900 mt-0.5">
            Estimated Daily Inhaled Dose
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Micrograms (µg) of PM2.5 breathed into lungs across home, commute, and outdoors.
          </p>
        </div>
        <button
          onClick={onOpenMath}
          className="text-xs font-semibold text-brand-700 bg-brand-50 hover:bg-brand-100 px-3 py-1.5 rounded-xl border border-brand-200 transition flex items-center gap-1 shrink-0"
        >
          <span>Formula</span>
          <ArrowUpRight className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Main Score Display */}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
        <label htmlFor="dose-member" className="text-xs font-semibold text-slate-600">
          Dose estimate for
        </label>
        <select
          id="dose-member"
          value={selectedMemberIndex}
          onChange={(event) => onMemberChange(Number(event.target.value))}
          className="max-w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-800"
          aria-label="Household member for dose estimate"
        >
          {profile.members.map((member, index) => (
            <option key={`${member.age_band}-${index}`} value={index}>
              Member {index + 1} · {AGE_LABELS[member.age_band]}
            </option>
          ))}
        </select>
      </div>
      <div className="mt-5 p-4 sm:p-5 bg-gradient-to-br from-slate-900 to-slate-800 rounded-2xl text-white">
        <div className="flex flex-col sm:flex-row sm:items-baseline justify-between gap-2">
          <div>
            <div className="flex items-baseline gap-2">
              <span className="text-4xl sm:text-5xl font-black text-white tracking-tight">{central}</span>
              <span className="text-base text-slate-300 font-semibold">µg PM2.5</span>
            </div>
            <p className="text-xs text-slate-300 mt-1">
              Selected member only; not a household total. Estimated range: <strong className="text-white">{low} – {high} µg</strong>
            </p>
          </div>

          <div className="sm:text-right mt-2 sm:mt-0 pt-2 sm:pt-0 border-t sm:border-t-0 border-slate-700">
            <span className="text-xs text-slate-400 block font-medium">Body Weight Normalised</span>
            <span className="text-lg font-bold text-emerald-400">
              {dose.per_kg_central.toFixed(2)} µg/kg
            </span>
          </div>
        </div>

        {/* Range bar */}
        <div className="mt-4 pt-4 border-t border-slate-800">
          <div className="flex justify-between text-[11px] text-slate-400 mb-1.5">
            <span>Low: {low} µg</span>
            <span className="text-emerald-400 font-semibold">Central: {central} µg</span>
            <span>High: {high} µg</span>
          </div>
          <div
            className="relative w-full bg-gradient-to-r from-emerald-500 via-amber-400 to-rose-500 h-2 rounded-full"
            role="img"
            aria-label={`Central estimate is ${central} micrograms, positioned within the ${low} to ${high} microgram range`}
          >
            <span
              className="absolute top-1/2 h-4 w-1 -translate-x-1/2 -translate-y-1/2 rounded bg-white ring-1 ring-slate-900"
              style={{ left: `${centralPosition}%` }}
            />
          </div>
        </div>
      </div>

      {/* Microenvironment Breakdown */}
      <div className="mt-6">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-3">
          Where Your Exposure Comes From
        </h3>
        <div className="space-y-2.5">
          {Object.entries(dose.microenv_share).map(([me, share]) => (
            <div key={me} className="space-y-1">
              <div className="flex justify-between text-xs text-slate-700 font-medium">
                <span>{meLabels[me] || me}</span>
                <span className="font-bold text-slate-900">{(share * 100).toFixed(0)}%</span>
              </div>
              <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
                <div
                  className="bg-brand-600 h-full rounded-full transition-all duration-500"
                  style={{ width: `${Math.min(100, Math.max(2, share * 100))}%` }}
                ></div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
