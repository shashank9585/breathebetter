import React from 'react';
import { Activity, Database, AlertCircle, Sparkles } from 'lucide-react';

interface Props {
  source: string;
  freshness: string;
}

export const DataFreshnessBadge: React.FC<Props> = ({ source, freshness }) => {
  const label = freshness.toLowerCase();

  const configs: Record<string, { bg: string; text: string; icon: React.ReactNode; tooltip: string }> = {
    live: {
      bg: 'bg-emerald-50 border-emerald-200',
      text: 'text-emerald-700',
      icon: <Activity className="w-3 h-3 text-emerald-600 animate-pulse" />,
      tooltip: 'Recently fetched data from the configured upstream source',
    },
    cached: {
      bg: 'bg-blue-50 border-blue-200',
      text: 'text-blue-700',
      icon: <Database className="w-3 h-3 text-blue-600" />,
      tooltip: 'Cached upstream data (<15m old for air, <60m for forecast)',
    },
    stale: {
      bg: 'bg-amber-50 border-amber-200',
      text: 'text-amber-700',
      icon: <AlertCircle className="w-3 h-3 text-amber-600" />,
      tooltip: 'Network unavailable; displaying last cached reading (>15m old)',
    },
    demo: {
      bg: 'bg-purple-50 border-purple-200',
      text: 'text-purple-700',
      icon: <Sparkles className="w-3 h-3 text-purple-600" />,
      tooltip: 'Illustrative bundled demo fixture; this is not a current observation',
    },
  };

  const current = configs[label] || {
    bg: 'bg-slate-50 border-slate-200',
    text: 'text-slate-600',
    icon: <AlertCircle className="w-3 h-3 text-slate-500" />,
    tooltip: `Data freshness is unknown (${freshness || 'not reported'})`,
  };

  return (
    <div
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-xs font-medium ${current.bg} ${current.text}`}
      title={current.tooltip}
    >
      {current.icon}
      <span className="capitalize">{configs[label] ? label : 'unknown'} Data</span>
      <span className="text-[10px] opacity-75">({source})</span>
    </div>
  );
};
