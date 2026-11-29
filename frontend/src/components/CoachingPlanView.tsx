import React, { useState } from 'react';
import { Sparkles, Clock, Check, Copy, Share2, AlertTriangle } from 'lucide-react';
import { CoachingPlan } from '../types';

interface Props {
  plan: CoachingPlan;
  source: 'llm' | 'fallback';
}

export const CoachingPlanView: React.FC<Props> = ({ plan, source }) => {
  const [copied, setCopied] = useState<boolean>(false);

  const handleCopyRwa = () => {
    navigator.clipboard.writeText(plan.rwa_message);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  return (
    <div className="bg-white border border-slate-200 rounded-3xl p-5 sm:p-6 shadow-sm space-y-5">
      {/* Title */}
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <div className="p-1.5 bg-brand-100 text-brand-700 rounded-lg">
            <Sparkles className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-900">Personalized Daily Action Plan</h2>
            <p className="text-xs text-slate-500">
              Grounded advice derived directly from your household dose & weather data.
            </p>
          </div>
        </div>

        <span className={`text-[11px] font-semibold px-2.5 py-1 rounded-full ${source === 'llm' ? 'bg-purple-50 text-purple-700 border border-purple-200' : 'bg-slate-100 text-slate-700 border border-slate-200'}`}>
          {source === 'llm' ? '✨ AI Synthesized' : '🛡️ Verified Template'}
        </span>
      </div>

      {/* Summary Box */}
      <div className="p-4 bg-slate-50 border border-slate-200 rounded-2xl">
        <p className="text-sm text-slate-800 leading-relaxed font-medium">
          {plan.summary}
        </p>
      </div>

      {/* Schedule Timeline */}
      <div>
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-3 flex items-center gap-1.5">
          <Clock className="w-3.5 h-3.5 text-slate-500" />
          <span>Recommended Routine Timeline</span>
        </h3>
        <div className="space-y-3">
          {plan.schedule.map((block, i) => (
            <div key={i} className="p-3.5 border border-slate-200 rounded-xl bg-white shadow-xs space-y-1">
              <span className="text-xs font-bold text-brand-700 bg-brand-50 px-2 py-0.5 rounded-md inline-block">
                {block.time_block}
              </span>
              <p className="text-xs font-bold text-slate-900 mt-1">{block.action}</p>
              <p className="text-xs text-slate-600 leading-relaxed">{block.why}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Medical Caution Banner */}
      <div className="p-3.5 bg-amber-50 border border-amber-200 rounded-2xl flex items-start gap-2.5">
        <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
        <p className="text-xs text-amber-900 font-medium leading-relaxed">
          {plan.caution_note}
        </p>
      </div>

      {/* RWA WhatsApp Message Generator */}
      <div className="p-4 bg-emerald-50/60 border border-emerald-200 rounded-2xl space-y-2">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5">
            <Share2 className="w-4 h-4 text-emerald-700" />
            <h4 className="text-xs font-bold text-emerald-950">Society / WhatsApp Notice</h4>
          </div>
          <button
            onClick={handleCopyRwa}
            className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg transition"
          >
            {copied ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
            <span>{copied ? 'Copied!' : 'Copy Text'}</span>
          </button>
        </div>
        <p className="text-xs text-emerald-900 bg-white p-3 rounded-xl border border-emerald-100 font-mono leading-relaxed">
          {plan.rwa_message}
        </p>
      </div>
    </div>
  );
};
