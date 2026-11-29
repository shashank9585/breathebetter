import React, { useEffect, useState } from 'react';
import { X, Calculator } from 'lucide-react';
import { fetchMethodology } from '../lib/api';

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

export const ShowTheMathModal: React.FC<Props> = ({ isOpen, onClose }) => {
  const [params, setParams] = useState<any>(null);

  useEffect(() => {
    if (isOpen && !params) {
      fetchMethodology()
        .then((data) => setParams(data.parameters))
        .catch((err) => console.error(err));
    }
  }, [isOpen, params]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs">
      <div className="bg-white rounded-3xl max-w-2xl w-full max-h-[85vh] flex flex-col shadow-2xl border border-slate-100 overflow-hidden">
        {/* Header */}
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="p-2 bg-brand-100 text-brand-700 rounded-xl">
              <Calculator className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900">Show the Math & Assumptions</h2>
              <p className="text-xs text-slate-500">Full transparency: formulas, uncertainty ranges, and citations.</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-600 rounded-lg">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-5 overflow-y-auto space-y-6 text-xs text-slate-700">
          {/* Formula 1: Dose */}
          <div className="p-4 bg-slate-50 rounded-2xl border border-slate-200 space-y-2">
            <h3 className="font-bold text-slate-900 text-sm">1. Personal Inhaled Dose Equation</h3>
            <div className="font-mono bg-white p-3 rounded-xl border border-slate-200 text-slate-800 text-[11px] overflow-x-auto">
              Dose_µg = ∑ [ C_e,i (µg/m³) × Inhalation_Rate_(age,activity) (m³/h) × Duration_i (h) ]
            </div>
            <p className="text-slate-600 leading-relaxed">
              Integrates PM2.5 concentration across each microenvironment (home closed, commuting, outdoors) with age-appropriate physical ventilation volumes.
            </p>
          </div>

          {/* Formula 2: Indoor Mass Balance */}
          <div className="p-4 bg-slate-50 rounded-2xl border border-slate-200 space-y-2">
            <h3 className="font-bold text-slate-900 text-sm">2. Steady-State Indoor Mass Balance</h3>
            <div className="font-mono bg-white p-3 rounded-xl border border-slate-200 text-slate-800 text-[11px] overflow-x-auto">
              C_indoor = ( P × a × C_outdoor + S / V ) / ( a + k + CADR / V )
            </div>
            <ul className="list-disc pl-4 space-y-1 text-slate-600">
              <li><strong>P:</strong> Particulate penetration factor through building envelope.</li>
              <li><strong>a:</strong> Air exchange rate (h⁻¹), calibrated for leaky vs sealed homes.</li>
              <li><strong>k:</strong> Natural deposition rate (settling onto surfaces).</li>
              <li><strong>CADR / V:</strong> Clean Air Delivery Rate divided by room volume (Air changes per hour from filtration).</li>
            </ul>
          </div>

          {/* Parameters Table */}
          <div>
            <h3 className="font-bold text-slate-900 text-sm mb-2">3. Config Constants & Verified Sources</h3>
            <div className="border border-slate-200 rounded-2xl overflow-hidden">
              <table className="w-full text-left border-collapse text-[11px]">
                <thead className="bg-slate-100 text-slate-700 border-b border-slate-200">
                  <tr>
                    <th className="p-2.5 font-bold">Parameter</th>
                    <th className="p-2.5 font-bold">Central</th>
                    <th className="p-2.5 font-bold">Range</th>
                    <th className="p-2.5 font-bold">Status</th>
                    <th className="p-2.5 font-bold">Source</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  <tr>
                    <td className="p-2.5 font-medium">Adult Resting IR</td>
                    <td className="p-2.5">0.49 m³/h</td>
                    <td className="p-2.5">0.38 – 0.60</td>
                    <td className="p-2.5"><span className="px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded font-semibold text-[10px]">assumption</span></td>
                    <td className="p-2.5 text-slate-500">US EPA Exposure Factors Handbook 2011</td>
                  </tr>
                  <tr>
                    <td className="p-2.5 font-medium">Child 3-6 Resting IR</td>
                    <td className="p-2.5">0.26 m³/h</td>
                    <td className="p-2.5">0.20 – 0.32</td>
                    <td className="p-2.5"><span className="px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded font-semibold text-[10px]">assumption</span></td>
                    <td className="p-2.5 text-slate-500">US EPA Exposure Factors Handbook 2011</td>
                  </tr>
                  <tr>
                    <td className="p-2.5 font-medium">DIY CR Box CADR</td>
                    <td className="p-2.5">180 m³/h</td>
                    <td className="p-2.5">120 – 270</td>
                    <td className="p-2.5"><span className="px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded font-semibold text-[10px]">assumption</span></td>
                    <td className="p-2.5 text-slate-500">Christopherson et al. (2021)</td>
                  </tr>
                  <tr>
                    <td className="p-2.5 font-medium">Metro Transit EF</td>
                    <td className="p-2.5">0.038 kg/km</td>
                    <td className="p-2.5">0.025 – 0.055</td>
                    <td className="p-2.5"><span className="px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded font-semibold text-[10px]">assumption</span></td>
                    <td className="p-2.5 text-slate-500">DMRC Sustainability Report proxy</td>
                  </tr>
                  <tr>
                    <td className="p-2.5 font-medium">Solo Petrol Car EF</td>
                    <td className="p-2.5">0.21 kg/km</td>
                    <td className="p-2.5">0.16 – 0.27</td>
                    <td className="p-2.5"><span className="px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded font-semibold text-[10px]">assumption</span></td>
                    <td className="p-2.5 text-slate-500">IPCC 2006 Transport Factors</td>
                  </tr>
                  <tr>
                    <td className="p-2.5 font-medium">Walking / Biking EF</td>
                    <td className="p-2.5">0.00 kg/km</td>
                    <td className="p-2.5">0.00</td>
                    <td className="p-2.5"><span className="px-1.5 py-0.5 bg-emerald-100 text-emerald-700 rounded font-semibold text-[10px]">verified</span></td>
                    <td className="p-2.5 text-slate-500">Operational zero emissions</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
