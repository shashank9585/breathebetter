import React, { useState } from 'react';
import { Layers, CheckCircle2, Box, ChevronDown, ChevronUp, AlertCircle } from 'lucide-react';
import { IAQTier, HouseholdProfile } from '../types';

interface Props {
  tiers: IAQTier[];
  profile: HouseholdProfile;
  onUpdateDimensions?: (length: number, width: number, height: number) => void;
}

export const IAQLadder: React.FC<Props> = ({ tiers, profile }) => {
  const [activeTab, setActiveTab] = useState<number>(0);
  const [showCrDetails, setShowCrDetails] = useState<boolean>(false);

  const roomVol = (profile.room_length_m * profile.room_width_m * profile.room_height_m).toFixed(1);

  return (
    <div className="bg-white border border-slate-200 rounded-3xl p-5 sm:p-6 shadow-sm">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <div className="p-1.5 bg-blue-100 text-blue-700 rounded-lg">
              <Layers className="w-4 h-4" />
            </div>
            <h2 className="text-xl font-bold text-slate-900">Indoor Air Quality Ladder</h2>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Budget-aware actions with computed ACH ({roomVol} m³ room volume).
          </p>
        </div>

        {/* Room volume quick view */}
        <div className="inline-flex items-center gap-1.5 text-xs text-slate-600 bg-slate-100 px-3 py-1.5 rounded-xl border border-slate-200">
          <span>Room: <strong>{profile.room_length_m}m × {profile.room_width_m}m × {profile.room_height_m}m</strong></span>
        </div>
      </div>

      {/* Tier selector pills */}
      <div className="flex items-center gap-2 overflow-x-auto py-3.5 no-scrollbar">
        {tiers.map((t, idx) => (
          <button
            key={t.tier}
            onClick={() => setActiveTab(idx)}
            className={`px-3.5 py-2 text-xs font-semibold rounded-xl whitespace-nowrap transition border text-left ${
              activeTab === idx
                ? 'bg-brand-600 text-white border-brand-600 shadow-sm'
                : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
            }`}
          >
            <div className="font-bold">{t.label.split('—')[0]}</div>
            <div className={`text-[10px] ${activeTab === idx ? 'text-brand-100' : 'text-slate-500'}`}>
              {t.cost_inr_approx}
            </div>
          </button>
        ))}
      </div>

      {/* Active Tier Card */}
      {tiers[activeTab] && (
        <div className="p-5 bg-slate-50 border border-slate-200 rounded-2xl space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-baseline justify-between gap-2 border-b border-slate-200 pb-3">
            <div>
              <h3 className="text-base font-bold text-slate-900">{tiers[activeTab].label}</h3>
              <p className="text-xs text-slate-600 mt-0.5">{tiers[activeTab].description}</p>
            </div>
            <div className="sm:text-right shrink-0">
              <span className="text-[11px] font-bold text-slate-500 uppercase block">Estimated Indoor PM2.5</span>
              <span className="text-xl font-black text-slate-900">
                ~{tiers[activeTab].indoor_pm25_central_ugm3.toFixed(0)} µg/m³
              </span>
            </div>
          </div>

          {/* Computed ACH & CADR badge */}
          {tiers[activeTab].cadr_m3_per_h > 0 && (
            <div className="flex items-center gap-3 p-3 bg-white border border-slate-200 rounded-xl text-xs">
              <div>
                <span className="text-slate-500 block">Clean Air Delivery (CADR):</span>
                <strong className="text-slate-800">{tiers[activeTab].cadr_m3_per_h} m³/h</strong>
              </div>
              <div className="border-l border-slate-200 pl-3">
                <span className="text-slate-500 block">Computed Air Changes/Hour (ACH):</span>
                <strong className="text-brand-700 font-bold">{tiers[activeTab].ach_computed.toFixed(1)} h⁻¹</strong>
              </div>
            </div>
          )}

          {/* Action List */}
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-slate-700 block mb-2">
              Recommended Steps:
            </span>
            <ul className="space-y-1.5">
              {tiers[activeTab].actions.map((act, i) => (
                <li key={i} className="text-xs text-slate-700 flex items-start gap-2">
                  <CheckCircle2 className="w-3.5 h-3.5 text-brand-600 shrink-0 mt-0.5" />
                  <span>{act}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* DIY Corsi-Rosenthal Box Special Card */}
          {tiers[activeTab].label.includes('Tier 2') && (
            <div className="mt-3 p-3.5 bg-blue-50 border border-blue-200 rounded-xl">
              <button
                onClick={() => setShowCrDetails(!showCrDetails)}
                className="w-full flex items-center justify-between text-xs font-bold text-blue-900"
              >
                <div className="flex items-center gap-1.5">
                  <Box className="w-4 h-4 text-blue-600" />
                  <span>How to Build a Corsi-Rosenthal Box (Step-by-Step Guide)</span>
                </div>
                {showCrDetails ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              </button>

              {showCrDetails && (
                <div className="mt-3 text-xs text-blue-800 space-y-2 border-t border-blue-200 pt-2.5">
                  <p>
                    1. <strong>Materials:</strong> 1 standard 20-inch box fan (Rs 1,200), 4 MERV-13 air filters (Rs 1,600), duct tape, and cardboard.
                  </p>
                  <p>
                    2. <strong>Assembly:</strong> Tape the 4 filters into a square box with airflow pointing inward. Tape the box fan on top facing upward (blowing filtered air toward the ceiling). Seal the bottom with cardboard.
                  </p>
                  <p>
                    3. <strong>Operation:</strong> Run on medium speed in your bedroom. Published university studies (Christopherson et al. 2021) document &gt;180 m³/h CADR at ~1/5th the cost of commercial purifiers.
                  </p>
                </div>
              )}
            </div>
          )}

          {/* Scientific Honesty Disclaimer */}
          <div className="text-[11px] text-slate-500 bg-white p-2.5 rounded-lg border border-slate-200 flex items-start gap-1.5">
            <AlertCircle className="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5" />
            <span>
              <strong>Scientific Note:</strong> Indoor houseplants, tulsi leaves, and steam inhalation do not produce measurable PM2.5 particulate reduction and are not recommended by environmental health bodies.
            </span>
          </div>
        </div>
      )}
    </div>
  );
};
