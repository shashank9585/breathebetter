import React, { useEffect, useState } from 'react';
import { X, Download, Copy, Check, Share2 } from 'lucide-react';

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

export const RwaShareModal: React.FC<Props> = ({ isOpen, onClose }) => {
  const [societyName, setSocietyName] = useState<string>('Palm Greens RWA');
  const [numFlats, setNumFlats] = useState<number>(80);
  const [copied, setCopied] = useState<boolean>(false);
  const [impact, setImpact] = useState<{
    co2_reduction_low_kg_per_day: number;
    co2_reduction_central_kg_per_day: number;
    co2_reduction_high_kg_per_day: number;
  } | null>(null);

  useEffect(() => {
    if (!isOpen) return;
    fetch('/api/v1/community/impact', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        habits: ['no_idling', 'school_carpool', 'zero_waste_burning'],
        num_flats: numFlats,
      }),
    })
      .then((res) => {
        if (!res.ok) throw new Error('Failed to compute community impact');
        return res.json();
      })
      .then(setImpact)
      .catch((err) => console.error(err));
  }, [isOpen, numFlats]);

  if (!isOpen) return null;

  const co2Low = impact?.co2_reduction_low_kg_per_day ?? 0;
  const co2Central = impact?.co2_reduction_central_kg_per_day ?? 0;
  const co2High = impact?.co2_reduction_high_kg_per_day ?? 0;
  const co2Est = co2Central.toFixed(1);
  const svgUrl = `/api/v1/share/card.svg?community_name=${encodeURIComponent(societyName)}&num_flats=${numFlats}&co2_saved_kg=${co2Est}`;

  const whatsappMessage = `*BreatheBetter Community Action Alert — ${societyName}*\n\n` +
    `Hello neighbours! To combat winter smog in our neighbourhood:\n` +
    `1. Turn off vehicle engines at gates (Zero Idling)\n` +
    `2. Coordinate school trip carpooling for children\n` +
    `3. Zero tolerance for open leaf/waste burning\n\n` +
    `Together across ${numFlats} flats, the estimated range is ${co2Low.toFixed(1)}–${co2High.toFixed(1)} kg of CO2 prevented per day (central estimate ${co2Est} kg).\n` +
    `See your family's personal inhaled dose in the BreatheBetter app.`;

  const handleCopyText = () => {
    navigator.clipboard.writeText(whatsappMessage);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  const handleDownload = () => {
    window.open(svgUrl, '_blank');
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs">
      <div className="bg-white rounded-3xl max-w-xl w-full max-h-[90vh] flex flex-col shadow-2xl border border-slate-100 overflow-hidden">
        {/* Header */}
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="p-2 bg-emerald-100 text-emerald-700 rounded-xl">
              <Share2 className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900">RWA WhatsApp Share Card</h2>
              <p className="text-xs text-slate-500">Multiply clean air impact across your apartment society.</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-600 rounded-lg">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-5 overflow-y-auto space-y-4 text-xs">
          {/* Controls */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="font-bold text-slate-700 block mb-1">Society / Colony Name</label>
              <input
                type="text"
                value={societyName}
                onChange={(e) => setSocietyName(e.target.value)}
                maxLength={45}
                className="w-full bg-slate-50 border border-slate-300 rounded-xl p-2 font-medium"
              />
            </div>
            <div>
              <label className="font-bold text-slate-700 block mb-1">
                Participating Households: <strong>{numFlats} flats</strong>
              </label>
              <input
                type="range"
                min="10"
                max="500"
                step="5"
                value={numFlats}
                onChange={(e) => setNumFlats(Number(e.target.value))}
                className="w-full mt-2 accent-brand-600"
              />
            </div>
          </div>

          {impact && (
            <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-emerald-900">
              Estimated collective impact: <strong>{co2Low.toFixed(1)}–{co2High.toFixed(1)} kg CO2/day</strong>
              {' '}(central: {co2Central.toFixed(1)} kg/day). Range reflects configured assumptions.
            </div>
          )}

          {/* Card Preview */}
          <div className="border border-slate-200 rounded-2xl overflow-hidden shadow-xs bg-slate-50">
            <img src={svgUrl} alt="RWA Share Card" className="w-full h-auto block" />
          </div>

          {/* Action Buttons */}
          <div className="flex flex-col sm:flex-row items-center justify-end gap-2 pt-2">
            <button
              onClick={handleDownload}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-1.5 px-4 py-2 font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-xl transition"
            >
              <Download className="w-4 h-4" />
              <span>Download SVG Card</span>
            </button>
            <button
              onClick={handleCopyText}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-1.5 px-4 py-2 font-bold text-white bg-emerald-600 hover:bg-emerald-700 rounded-xl transition shadow-xs"
            >
              {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
              <span>{copied ? 'Copied WhatsApp Message!' : 'Copy WhatsApp Message'}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
