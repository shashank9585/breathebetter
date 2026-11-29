import React, { useState, useEffect } from 'react';
import { ArrowLeftRight, Leaf, ShieldAlert, TrendingDown, TrendingUp } from 'lucide-react';
import { HouseholdProfile, SwapResult } from '../types';
import { evaluateSwap } from '../lib/api';

interface Props {
  profile: HouseholdProfile;
  memberIndex: number;
  outdoorPm25: number;
}

export const RoutineSwapper: React.FC<Props> = ({ profile, memberIndex, outdoorPm25 }) => {
  const [selectedSwap, setSelectedSwap] = useState<string>('two_wheeler_to_metro');
  const [result, setResult] = useState<SwapResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const swapOptions = [
    { id: 'two_wheeler_to_metro', label: 'Bike to Metro' },
    { id: 'car_to_metro', label: 'Car to Metro' },
    { id: 'car_to_carpool', label: 'Car to Carpool' },
    { id: 'incense_off', label: 'No Incense / Dhoop' },
    { id: 'dry_sweep_to_damp_mop', label: 'Damp Mop vs Dry Sweep' },
  ];

  useEffect(() => {
    let isMounted = true;
    setLoading(true);
    setError('');
    setResult(null);
    evaluateSwap(selectedSwap, profile, outdoorPm25, memberIndex)
      .then((data) => {
        if (isMounted) setResult(data);
      })
      .catch((err) => {
        if (isMounted) {
          setError(err instanceof Error ? err.message : 'Routine comparison unavailable');
        }
      })
      .finally(() => {
        if (isMounted) setLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, [selectedSwap, profile, memberIndex, outdoorPm25]);

  const hasDivergence = result?.explanation_flags?.includes('emissions_down_exposure_up');

  return (
    <div className="bg-white border border-slate-200 rounded-3xl p-5 sm:p-6 shadow-sm">
      {/* Title */}
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <div className="p-1.5 bg-amber-100 text-amber-700 rounded-lg">
              <ArrowLeftRight className="w-4 h-4" />
            </div>
            <h2 className="text-xl font-bold text-slate-900">Routine Swapper</h2>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Member {memberIndex + 1} · Exposure and emissions are separate quantities.
          </p>
        </div>
      </div>

      {/* Swap Toggle Tabs */}
      <div className="flex items-center gap-1.5 overflow-x-auto py-3 no-scrollbar">
        {swapOptions.map((opt) => (
          <button
            key={opt.id}
            onClick={() => setSelectedSwap(opt.id)}
            className={`px-3 py-1.5 text-xs font-semibold rounded-xl whitespace-nowrap transition border ${
              selectedSwap === opt.id
                ? 'bg-slate-900 text-white border-slate-900'
                : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>

      {/* Dual Meters */}
      {result && (
        <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-3.5">
          {/* Meter 1: Personal Exposure */}
          <div className="p-4 rounded-2xl border border-slate-200 bg-slate-50 flex flex-col justify-between">
            <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block">
              1. Personal Inhaled Dose
            </span>
            <div className="my-2 flex items-baseline gap-2">
              <span className={`text-3xl font-black ${result.exposure_delta_central_ug <= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                {result.exposure_delta_central_ug <= 0 ? '' : '+'}
                {result.exposure_delta_central_ug.toFixed(0)}
              </span>
              <span className="text-xs font-semibold text-slate-600">µg PM2.5</span>
            </div>
            <div className="text-xs text-slate-500 flex items-center gap-1 font-medium">
              {result.exposure_delta_central_ug <= 0 ? (
                <>
                  <TrendingDown className="w-3.5 h-3.5 text-emerald-600" />
                  <span>Reduces your inhaled lung burden</span>
                </>
              ) : (
                <>
                  <TrendingUp className="w-3.5 h-3.5 text-rose-600" />
                  <span>Higher outdoor/traffic exposure</span>
                </>
              )}
            </div>
          </div>

          {/* Meter 2: Street Emissions */}
          <div className="p-4 rounded-2xl border border-slate-200 bg-slate-50 flex flex-col justify-between">
            <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block">
              2.               Change in Street Emissions
            </span>
            <div className="my-2 flex items-baseline gap-2">
              <span className={`text-3xl font-black ${result.co2_delta_central_kg < 0 ? 'text-emerald-600' : result.co2_delta_central_kg > 0 ? 'text-rose-600' : 'text-slate-700'}`}>
                {Math.abs(result.co2_delta_central_kg).toFixed(2)}
              </span>
              <span className="text-xs font-semibold text-slate-600">
                kg CO2 {result.co2_delta_central_kg < 0 ? 'avoided' : result.co2_delta_central_kg > 0 ? 'added' : 'change'}
              </span>
            </div>
            <div className="text-xs text-slate-500 flex items-center gap-1 font-medium">
              <Leaf className="w-3.5 h-3.5 text-emerald-600" />
              <span>Tailpipe / operational climate impact</span>
            </div>
          </div>
        </div>
      )}

      {/* Divergence Alert */}
      {hasDivergence && (
        <div className="mt-3.5 p-3.5 bg-amber-50 border border-amber-200 rounded-2xl flex items-start gap-2.5">
          <ShieldAlert className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
          <p className="text-xs text-amber-900 leading-relaxed font-medium">
            <strong>Divergence Note:</strong> Lower emissions does not always mean lower personal exposure. If you cycle or walk near high-density traffic, heavy respiration may result in higher inhaled particles despite zero tailpipe emissions.
          </p>
        </div>
      )}

      {loading && (
        <p role="status" className="mt-3 text-xs text-slate-500">Updating comparison…</p>
      )}
      {error && (
        <p role="alert" className="mt-3 text-xs text-rose-700">
          Comparison unavailable: {error}
        </p>
      )}

      {/* Swap Description */}
      {result && (
        <p className="text-xs text-slate-600 mt-3 italic">
          {result.description}
        </p>
      )}
    </div>
  );
};
