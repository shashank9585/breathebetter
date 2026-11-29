import React from 'react';
import { Wind, AlertTriangle, Calculator, Users, Map as MapIcon, Navigation, Share2, BarChart3 } from 'lucide-react';
import { Language } from '../types';

interface NavbarProps {
  language: Language;
  onLanguageChange: (lang: Language) => void;
  onOpenProfile: () => void;
  onOpenMath: () => void;
  onOpenLimitations: () => void;
  onOpenMap: () => void;
  onOpenRoutes: () => void;
  onOpenRwa: () => void;
  onOpenEval: () => void;
  onLoadDemo: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  language,
  onLanguageChange,
  onOpenProfile,
  onOpenMath,
  onOpenLimitations,
  onOpenMap,
  onOpenRoutes,
  onOpenRwa,
  onOpenEval,
  onLoadDemo,
}) => {
  return (
    <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200">
      <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between gap-3">
        {/* Brand */}
        <div className="flex items-center gap-2 min-w-0">
          <div className="bg-brand-600 text-white p-2 rounded-xl shadow-sm shrink-0">
            <Wind className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <h1 className="text-lg font-bold text-slate-900 leading-tight truncate">BreatheBetter</h1>
            <p className="text-xs text-slate-500 hidden sm:block">Urban Air Quality & Smog Assistant</p>
          </div>
        </div>

        {/* Feature Navigation Tabs */}
        <div className="hidden lg:flex items-center gap-1.5 text-xs font-semibold">
          <button
            onClick={onOpenMap}
            className="flex items-center gap-1 px-3 py-1.5 text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg transition"
          >
            <MapIcon className="w-3.5 h-3.5 text-emerald-600" />
            <span>Heat Map</span>
          </button>
          <button
            onClick={onOpenRoutes}
            className="flex items-center gap-1 px-3 py-1.5 text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg transition"
          >
            <Navigation className="w-3.5 h-3.5 text-blue-600" />
            <span>Clean Route</span>
          </button>
          <button
            onClick={onOpenRwa}
            className="flex items-center gap-1 px-3 py-1.5 text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg transition"
          >
            <Share2 className="w-3.5 h-3.5 text-purple-600" />
            <span>RWA Card</span>
          </button>
          <button
            onClick={onOpenEval}
            className="flex items-center gap-1 px-3 py-1.5 text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg transition"
          >
            <BarChart3 className="w-3.5 h-3.5 text-amber-600" />
            <span>LLM Eval</span>
          </button>
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-2">
          {/* Demo Button */}
          <button
            onClick={onLoadDemo}
            className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-emerald-50 text-emerald-700 hover:bg-emerald-100 border border-emerald-200 rounded-lg transition"
            title="Load 4-person Delhi smog day profile"
          >
            <Users className="w-3.5 h-3.5" />
            <span>Demo</span>
          </button>

          {/* Show the math button */}
          <button
            onClick={onOpenMath}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg transition"
            title="Show mathematical formulas and citations"
          >
            <Calculator className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Math</span>
          </button>

          {/* Limitations button */}
          <button
            onClick={onOpenLimitations}
            className="hidden sm:inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium text-slate-700 bg-slate-100 hover:bg-slate-200 rounded-lg transition"
            title="Honest limitations & disclaimers"
          >
            <AlertTriangle className="w-3.5 h-3.5 text-amber-500" />
            <span>Caveats</span>
          </button>

          {/* Language selector */}
          <select
            value={language}
            onChange={(e) => onLanguageChange(e.target.value as Language)}
            className="text-xs font-semibold bg-slate-100 border border-slate-300 text-slate-800 rounded-lg px-2 py-1.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
          >
            <option value="en">EN</option>
            <option value="hi">हिन्दी</option>
            <option value="hinglish">Hinglish</option>
          </select>

          {/* Profile Edit */}
          <button
            onClick={onOpenProfile}
            className="px-3 py-1.5 text-xs font-semibold bg-slate-900 hover:bg-slate-800 text-white rounded-lg transition"
          >
            Profile
          </button>
        </div>
      </div>
    </header>
  );
};
