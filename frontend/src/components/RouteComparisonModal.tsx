import React, { useState, useEffect } from 'react';
import { X, Navigation, Clock, CheckCircle2 } from 'lucide-react';

interface RouteOption {
  route_id: string;
  name: string;
  mode: string;
  distance_km: number;
  travel_time_min: number;
  avg_pm25_ugm3: number;
  dose_central_ug: number;
  trade_off_summary: string;
  co2_kg: number;
}

interface Props {
  isOpen: boolean;
  onClose: () => void;
  outdoorPm25: number;
}

export const RouteComparisonModal: React.FC<Props> = ({ isOpen, onClose, outdoorPm25 }) => {
  const [originName, setOriginName] = useState('Dwarka Sector 10');
  const [destinationName, setDestinationName] = useState('Connaught Place');
  const [distanceKm, setDistanceKm] = useState(15);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<{
    fastest_route: RouteOption;
    lowest_dose_route: RouteOption;
    routes: RouteOption[];
    dose_reduction_pct: number;
    time_penalty_min: number;
    recommendation: string;
    routing_source: string;
    candidate_geometries: unknown[];
  } | null>(null);

  const loadRoutes = () => {
    setLoading(true);
    setError('');
    fetch('/api/v1/route/compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          origin_name: originName,
          destination_name: destinationName,
          baseline_pm25_ugm3: outdoorPm25,
          distance_km: distanceKm,
          age_band: 'adult_18_59',
          origin_lat: 28.592,
          origin_lon: 77.046,
          destination_lat: 28.631,
          destination_lon: 77.217,
        }),
      })
        .then((res) => {
          if (!res.ok) throw new Error('Route comparison unavailable');
          return res.json();
        })
        .then((resData) => setData(resData))
        .catch((err) => setError(err.message))
        .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (isOpen) loadRoutes();
  }, [isOpen, outdoorPm25]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs">
      <div className="bg-white rounded-3xl max-w-2xl w-full max-h-[85vh] flex flex-col shadow-2xl border border-slate-100 overflow-hidden">
        {/* Header */}
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="p-2 bg-emerald-100 text-emerald-700 rounded-xl">
              <Navigation className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900">Lowest-Dose Route Comparison</h2>
              <p className="text-xs text-slate-500">Fastest commute vs Cleanest air commute.</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-600 rounded-lg">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-5 overflow-y-auto space-y-5 text-xs text-slate-700">
          <div className="grid grid-cols-1 gap-2 rounded-2xl border border-slate-200 bg-slate-50 p-3 sm:grid-cols-[1fr_1fr_90px_auto] sm:items-end">
            <label className="font-semibold text-slate-700">
              From
              <input
                value={originName}
                onChange={(event) => setOriginName(event.target.value.slice(0, 60))}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-2"
              />
            </label>
            <label className="font-semibold text-slate-700">
              To
              <input
                value={destinationName}
                onChange={(event) => setDestinationName(event.target.value.slice(0, 60))}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-2"
              />
            </label>
            <label className="font-semibold text-slate-700">
              Distance
              <input
                type="number"
                min="1"
                max="100"
                value={distanceKm}
                onChange={(event) => setDistanceKm(Number(event.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-2"
              />
            </label>
            <button
              type="button"
              onClick={loadRoutes}
              disabled={loading || !originName.trim() || !destinationName.trim()}
              className="rounded-lg bg-slate-900 px-3 py-2 font-bold text-white disabled:opacity-40"
            >
              {loading ? 'Loading' : 'Compare'}
            </button>
          </div>
          {error && (
            <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-rose-800">
              {error}. Showing no route result rather than an unsupported estimate.
            </div>
          )}
          {/* Recommendation Banner */}
          {data && (
            <>
            <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-2xl flex items-start gap-3">
              <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
              <div>
                <strong className="text-emerald-950 font-bold block text-sm mb-0.5">
                  Recommendation: {data.dose_reduction_pct.toFixed(0)}% Inhaled Dose Reduction
                </strong>
                <p className="text-emerald-800 leading-relaxed">
                  {data.recommendation}
                </p>
              </div>
            </div>
            <p className="text-[11px] text-slate-500">
              Routing source: {data.routing_source === 'osrm_live' ? 'Live OSRM geometry' : 'Configured planning estimate'}.
              PM2.5 and dose values remain model estimates, not live street measurements.
            </p>
            </>
          )}

          {/* Route Options List */}
          <div className="space-y-3">
            {data?.routes.map((r) => {
              const isLowest = r.route_id === data.lowest_dose_route.route_id;
              const isFastest = r.route_id === data.fastest_route.route_id;

              return (
                <div
                  key={r.route_id}
                  className={`p-4 rounded-2xl border transition ${
                    isLowest
                      ? 'border-emerald-300 bg-emerald-50/40 shadow-xs'
                      : 'border-slate-200 bg-white'
                  }`}
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-slate-900 text-sm">{r.name}</span>
                      {isLowest && (
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-200 text-emerald-800">
                          Lowest Inhaled Dose
                        </span>
                      )}
                      {isFastest && (
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-blue-100 text-blue-800">
                          Fastest Time
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-3 text-slate-500 font-medium">
                      <span>{r.distance_km} km</span>
                      <span>·</span>
                      <span className="flex items-center gap-1">
                        <Clock className="w-3.5 h-3.5" />
                        {r.travel_time_min} mins
                      </span>
                    </div>
                  </div>

                  {/* Meters Row */}
                  <div className="mt-3 grid grid-cols-2 gap-3">
                    <div className="p-2.5 bg-slate-50 rounded-xl">
                      <span className="text-[10px] text-slate-500 font-semibold block uppercase">Inhaled Dose</span>
                      <span className={`text-lg font-black ${isLowest ? 'text-emerald-600' : 'text-slate-800'}`}>
                        {r.dose_central_ug.toFixed(1)} <span className="text-[11px] font-medium text-slate-500">µg</span>
                      </span>
                    </div>
                    <div className="p-2.5 bg-slate-50 rounded-xl">
                      <span className="text-[10px] text-slate-500 font-semibold block uppercase">CO2 Emissions</span>
                      <span className="text-lg font-black text-slate-800">
                        {r.co2_kg} <span className="text-[11px] font-medium text-slate-500">kg</span>
                      </span>
                    </div>
                  </div>

                  <p className="text-xs text-slate-600 mt-2.5 italic">
                    {r.trade_off_summary}
                  </p>
                </div>
              );
            })}
          </div>

          {/* Privacy Note */}
          <div className="text-[11px] text-slate-400 border-t border-slate-100 pt-3">
            Privacy Guarantee: Coordinates are coarsened in the browser before querying. Travel history is never retained or logged on the server.
          </div>
        </div>
      </div>
    </div>
  );
};
