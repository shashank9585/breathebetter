import React from 'react';
import { DoorOpen, ShieldAlert, Clock, Info } from 'lucide-react';
import { VentilationResult } from '../types';

interface Props {
  ventilation: VentilationResult;
}

export const VentilationBanner: React.FC<Props> = ({ ventilation }) => {
  const isDemo = ventilation.freshness.toLowerCase() === 'demo';
  if (!ventilation.has_window) {
    return (
      <div className="bg-rose-50 border border-rose-200 rounded-2xl p-4 sm:p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div className="flex items-start gap-3.5">
          <div className="p-2.5 bg-rose-100 text-rose-700 rounded-xl shrink-0">
            <ShieldAlert className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-sm sm:text-base font-bold text-rose-900">
                {isDemo ? 'No Safe Window in Demo Scenario' : 'No Safe Ventilation Window Today'}
              </h2>
              <span className="text-[11px] font-semibold bg-rose-200 text-rose-800 px-2 py-0.5 rounded-full">
                Keep Closed
              </span>
            </div>
            <p className="text-xs sm:text-sm text-rose-800 mt-1 leading-relaxed">
              {ventilation.reason ||
                'Outdoor PM2.5 remains higher than indoor levels across the entire 48-hour forecast.'}
            </p>
            <p className="text-xs text-rose-600 mt-1.5 flex items-center gap-1 font-medium">
              <Info className="w-3.5 h-3.5" />
              Recommendation: Rely on indoor filtration, seal door gaps, and keep doors shut.
            </p>
          </div>
        </div>
      </div>
    );
  }

  const startH = ventilation.start_hour_index ?? 14;
  const endH = (ventilation.end_hour_index ?? 15) + 1;
  const startStr = `${startH.toString().padStart(2, '0')}:00`;
  const endStr = `${endH.toString().padStart(2, '0')}:00`;

  return (
    <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 sm:p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
      <div className="flex items-start gap-3.5">
        <div className="p-2.5 bg-emerald-100 text-emerald-700 rounded-xl shrink-0">
          <DoorOpen className="w-6 h-6" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-sm sm:text-base font-bold text-emerald-900">
              {isDemo ? 'Demo Ventilation Window' : 'Safe Ventilation Window'}: {startStr} – {endStr}
            </h2>
            <span className="text-[11px] font-semibold bg-emerald-200 text-emerald-800 px-2 py-0.5 rounded-full">
              Confidence: {ventilation.confidence || 'Medium'}
            </span>
          </div>
          <p className="text-xs sm:text-sm text-emerald-800 mt-1 leading-relaxed">
            Outdoor PM2.5 drops to ~{ventilation.outdoor_pm25_ugm3?.toFixed(0)} µg/m³ due to peak boundary layer height and daytime wind dispersion.
          </p>
          <p className="text-xs text-emerald-700 mt-1.5 flex items-center gap-1 font-medium">
            <Clock className="w-3.5 h-3.5" />
            Open windows for 15–30 minutes during this window, then reseal.
          </p>
        </div>
      </div>
    </div>
  );
};
