import React from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

interface Props {
  pm25Series: number[];
  times: string[];
  freshness: string;
  windowStart?: number;
  windowEnd?: number;
}

export const ForecastChart: React.FC<Props> = ({
  pm25Series,
  times,
  freshness,
  windowStart,
  windowEnd,
}) => {
  if (!pm25Series || pm25Series.length === 0) {
    return <div className="text-xs text-slate-400 p-4">No forecast series available.</div>;
  }

  // Display first 24 hours
  const hours = pm25Series.slice(0, 24);
  const data = hours.map((value, index) => ({
    hour: index,
    time: times[index] || String(index),
    value,
  }));
  const hasWindow = windowStart !== undefined && windowEnd !== undefined;
  const isDemo = freshness.toLowerCase() === 'demo';
  const sampleDate = times[0]?.slice(0, 10);

  return (
    <div className="bg-white border border-slate-200 rounded-3xl p-5 sm:p-6 shadow-sm">
      <div className="flex items-center justify-between gap-2 mb-3">
        <div>
          <h2 className="text-base sm:text-lg font-bold text-slate-900">
            24-Hour Outdoor PM2.5 Forecast
          </h2>
          <p className="text-xs text-slate-500">
            {isDemo
              ? `Illustrative demo scenario${sampleDate ? ` from ${sampleDate}` : ''} — not today's forecast.`
              : 'Hourly PM2.5 values from the reported data source.'}
          </p>
        </div>
        {hasWindow && (
          <span className="text-[11px] font-semibold bg-emerald-100 text-emerald-800 px-2.5 py-1 rounded-full shrink-0">
            Ventilation Window Shaded
          </span>
        )}
      </div>

      <div className="w-full h-52">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 10, right: 8, bottom: 0, left: -18 }}>
            <defs>
              <linearGradient id="pm25Fill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#e11d48" stopOpacity={0.35} />
                <stop offset="95%" stopColor="#e11d48" stopOpacity={0.03} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
            <XAxis
              dataKey="hour"
              tickFormatter={(hour) => {
                const time = data[Number(hour)]?.time || String(hour);
                return time.includes('T') ? time.slice(11, 16) : `${time}:00`;
              }}
              stroke="#94a3b8"
            />
            <YAxis stroke="#94a3b8" />
            <Tooltip
              formatter={(value) => [`${value} µg/m³`, 'PM2.5']}
              labelFormatter={(hour) => data[Number(hour)]?.time?.replace('T', ' ') || `Hour ${hour}`}
            />
            <ReferenceLine y={60} stroke="#10b981" strokeDasharray="4 4" label="Moderate" />
            {hasWindow && (
              <ReferenceArea
                x1={windowStart}
                x2={windowEnd}
                fill="#10b981"
                fillOpacity={0.16}
              />
            )}
            <Area type="monotone" dataKey="value" stroke="#e11d48" strokeWidth={2} fill="url(#pm25Fill)" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
