import React from 'react';
import { X, AlertTriangle, ShieldAlert } from 'lucide-react';

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

export const LimitationsModal: React.FC<Props> = ({ isOpen, onClose }) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs">
      <div className="bg-white rounded-3xl max-w-lg w-full max-h-[85vh] flex flex-col shadow-2xl border border-slate-100 overflow-hidden">
        {/* Header */}
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="p-2 bg-amber-100 text-amber-700 rounded-xl">
              <AlertTriangle className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900">Honest Limitations & Disclaimers</h2>
              <p className="text-xs text-slate-500">Transparent science beats exaggerated claims.</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-600 rounded-lg">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="p-5 overflow-y-auto space-y-4 text-xs text-slate-700 leading-relaxed">
          <div className="p-3.5 bg-amber-50 border border-amber-200 rounded-2xl flex items-start gap-2.5">
            <ShieldAlert className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
            <p className="text-amber-950 font-bold">
              Not Medical Advice: BreatheBetter estimates environmental exposure for routine planning only. It does not diagnose, treat, or prevent clinical conditions. If you or your family members experience shortness of breath, asthma attacks, or chest tightness, seek immediate medical attention.
            </p>
          </div>

          <div className="space-y-3">
            <div>
              <h3 className="font-bold text-slate-900 text-sm">1. Forecast & Dispersion Uncertainty</h3>
              <p className="text-slate-600 mt-0.5">
                Ventilation windows are calculated from atmospheric models (CAMS / Open-Meteo). Boundary layer height and local wind gusts can vary rapidly. Actual outdoor pollution during your window may diverge by ±15–25%.
              </p>
            </div>

            <div>
              <h3 className="font-bold text-slate-900 text-sm">2. Single-Zone Indoor Model</h3>
              <p className="text-slate-600 mt-0.5">
                Our indoor air model assumes uniform air mixing across a single room. In real apartments, room-to-room air exchange, drafting under doorways, and cooking plume dispersion produce micro-gradients.
              </p>
            </div>

            <div>
              <h3 className="font-bold text-slate-900 text-sm">3. Inhalation Rate Approximations</h3>
              <p className="text-slate-600 mt-0.5">
                Inhalation volumes are based on the US EPA Exposure Factors Handbook (2011) parameterized by age band and exertion level. Individual lung vital capacities and physical fitness will vary.
              </p>
            </div>

            <div>
              <h3 className="font-bold text-slate-900 text-sm">4. Emission Factor Assumptions</h3>
              <p className="text-slate-600 mt-0.5">
                CO2 tailpipe figures use standard Indian automotive and transit fleet averages (MoEFCC / IPCC proxy). Electric vehicle charging grid mixes and congested stop-and-go driving factors are estimated as ranges.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
