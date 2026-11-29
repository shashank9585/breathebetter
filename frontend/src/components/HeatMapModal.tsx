import { useEffect, useState, type FC } from 'react';
import { AlertTriangle, Map as MapIcon, X } from 'lucide-react';
import {
  LiveDelhiMap,
  type DelhiGridCell,
  type DelhiMapStation,
} from './LiveDelhiMap';

interface BoundingBox {
  min_lat: number;
  min_lon: number;
  max_lat: number;
  max_lon: number;
}

interface MapData {
  label: string;
  source: string;
  freshness: string;
  data_status: 'demo' | 'live' | 'stale' | 'unavailable' | 'no_data';
  timestamp: string | null;
  fetched_at: string | null;
  stations: DelhiMapStation[];
  grid: DelhiGridCell[];
  bounding_box: BoundingBox;
}

interface FireHotspot {
  lat: number;
  lon: number;
  confidence: string;
}

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

const REFRESH_INTERVAL_MS = 15 * 60 * 1000;

const statusLabel: Record<MapData['data_status'], string> = {
  demo: 'DEMO DATA',
  live: 'LIVE READINGS',
  stale: 'STALE READINGS',
  unavailable: 'LIVE DATA UNAVAILABLE',
  no_data: 'NO RECENT STATIONS',
};

const areaNames = [
  'West Delhi / NCR',
  'Central Delhi',
  'East Delhi / NCR',
  'North Delhi',
  'South Delhi',
];

const getStationArea = (station: DelhiMapStation) => {
  if (station.lon <= 77.12) return 'West Delhi / NCR';
  if (station.lon > 77.28) return 'East Delhi / NCR';
  if (station.lat > 28.68) return 'North Delhi';
  if (station.lat < 28.55) return 'South Delhi';
  return 'Central Delhi';
};

export const HeatMapModal: FC<Props> = ({ isOpen, onClose }) => {
  const [mapData, setMapData] = useState<MapData | null>(null);
  const [selectedCell, setSelectedCell] = useState<DelhiGridCell | null>(null);
  const [selectedStation, setSelectedStation] = useState<DelhiMapStation | null>(null);
  const [mapView, setMapView] = useState<'areas' | 'heatmap'>('areas');
  const [fireHotspots, setFireHotspots] = useState<FireHotspot[]>([]);
  const [fireError, setFireError] = useState('');
  const [fireSource, setFireSource] = useState('Loading overlay…');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [retryCount, setRetryCount] = useState(0);

  useEffect(() => {
    if (!isOpen) return;
    let active = true;
    const controller = new AbortController();

    const refreshMap = async () => {
      setLoading(true);
      try {
        const response = await fetch('/api/v1/map/grid', { signal: controller.signal });
        if (!response.ok) throw new Error('Spatial map request failed');
        const data = (await response.json()) as MapData;
        if (active) {
          setMapData(data);
          setError('');
        }
      } catch (reason) {
        if (active && !(reason instanceof DOMException && reason.name === 'AbortError')) {
          setError(reason instanceof Error ? reason.message : 'Spatial map request failed');
        }
      } finally {
        if (active) setLoading(false);
      }
    };

    void refreshMap();
    const timer = window.setInterval(() => void refreshMap(), REFRESH_INTERVAL_MS);
    return () => {
      active = false;
      controller.abort();
      window.clearInterval(timer);
    };
  }, [isOpen, retryCount]);

  useEffect(() => {
    if (!isOpen) return;
    const controller = new AbortController();
    setFireError('');
    setFireSource('Loading overlay…');
    fetch('/api/v1/map/fires', { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error('Fire hotspot data unavailable');
        return response.json();
      })
      .then((data) => {
        setFireHotspots(data.hotspots || []);
        setFireSource(data.source || 'Fire hotspot source unknown');
      })
      .catch((reason: unknown) => {
        if (reason instanceof DOMException && reason.name === 'AbortError') return;
        setFireHotspots([]);
        setFireSource('Unavailable');
        setFireError(reason instanceof Error ? reason.message : 'Fire hotspot data unavailable');
      });
    return () => controller.abort();
  }, [isOpen]);

  if (!isOpen) return null;

  const selectStation = (station: DelhiMapStation) => {
    setSelectedStation(station);
    setSelectedCell({
      lat: station.lat,
      lon: station.lon,
      pm25_ugm3: station.pm25_ugm3,
      distance_to_nearest_station_km: 0,
      nearest_station_id: station.id,
      category: station.is_stale ? 'Stale station reading' : 'Monitoring point',
      is_extrapolated: false,
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs">
      <div className="flex max-h-[92vh] w-full max-w-5xl flex-col overflow-hidden rounded-3xl border border-slate-100 bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-100 p-5">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-brand-100 p-2 text-brand-700">
              <MapIcon className="h-5 w-5" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-lg font-bold text-slate-900">Delhi NCR Air Quality Map</h2>
                {mapData && (
                  <span
                    className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${
                      mapData.data_status === 'live'
                        ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                        : mapData.data_status === 'demo'
                          ? 'border-amber-200 bg-amber-100 text-amber-800'
                          : 'border-slate-200 bg-slate-100 text-slate-700'
                    }`}
                  >
                    {statusLabel[mapData.data_status]}
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-500">
                OpenStreetMap basemap · mapped monitoring locations · optional IDW estimate layer
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close map"
            className="rounded-lg p-1 text-slate-400 hover:text-slate-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="space-y-4 overflow-y-auto p-5">
          {loading && (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
              {mapData ? 'Refreshing map readings…' : 'Loading map readings…'}
            </div>
          )}
          {error && (
            <div
              role="alert"
              className="flex items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800"
            >
              <span>
                {error}
                {mapData ? ' Showing the last successfully loaded response.' : ' No demo readings are substituted.'}
              </span>
              <button
                type="button"
                onClick={() => setRetryCount((count) => count + 1)}
                className="shrink-0 rounded-lg border border-rose-300 px-3 py-1 font-semibold hover:bg-rose-100"
              >
                Retry
              </button>
            </div>
          )}

          {mapData && (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-[11px] text-slate-600">
                <span><strong>Air data:</strong> {mapData.source}</span>
                <span className="rounded-full bg-white px-2 py-0.5 font-bold uppercase text-slate-700">
                  Cache: {mapData.freshness}
                </span>
                <span>
                  <strong>Latest observation:</strong>{' '}
                  {mapData.timestamp ? new Date(mapData.timestamp).toLocaleString() : 'Not available'}
                </span>
                {mapData.fetched_at && (
                  <span>
                    <strong>Fetched:</strong> {new Date(mapData.fetched_at).toLocaleString()}
                  </span>
                )}
              </div>

              {mapData.data_status !== 'live' && mapData.data_status !== 'demo' && (
                <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                  <span>
                    Live PM2.5 data is not currently available for interpolation. The basemap remains
                    real; no synthetic readings are shown in live mode.
                    {mapData.data_status === 'stale' &&
                      ' Older station readings remain visible as faded markers and are excluded from the heat layer.'}
                  </span>
                </div>
              )}
              {mapData.data_status === 'demo' && (
                <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                  Demo mode: station positions and PM2.5 readings are illustrative, not live monitoring data.
                </div>
              )}

              <div role="tablist" aria-label="Map display" className="flex gap-2">
                <button
                  type="button"
                  role="tab"
                  id="map-tab-areas"
                  aria-controls="map-panel-areas"
                  aria-selected={mapView === 'areas'}
                  onClick={() => setMapView('areas')}
                  className={`rounded-xl px-4 py-2 text-xs font-bold ${
                    mapView === 'areas'
                      ? 'bg-slate-900 text-white'
                      : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  Station bubbles
                </button>
                <button
                  type="button"
                  role="tab"
                  id="map-tab-heatmap"
                  aria-controls="map-panel-heatmap"
                  aria-selected={mapView === 'heatmap'}
                  onClick={() => setMapView('heatmap')}
                  className={`rounded-xl px-4 py-2 text-xs font-bold ${
                    mapView === 'heatmap'
                      ? 'bg-slate-900 text-white'
                      : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  PM2.5 heat map
                </button>
              </div>

              <div
                id={mapView === 'areas' ? 'map-panel-areas' : 'map-panel-heatmap'}
                role="tabpanel"
                aria-labelledby={mapView === 'areas' ? 'map-tab-areas' : 'map-tab-heatmap'}
              >
                <LiveDelhiMap
                  stations={mapData.stations}
                  grid={mapData.grid}
                  boundingBox={mapData.bounding_box}
                  hotspots={fireHotspots}
                  view={mapView}
                  onSelectStation={selectStation}
                  onSelectCell={(cell) => {
                    setSelectedStation(null);
                    setSelectedCell(cell);
                  }}
                />
              </div>

              <div className="flex flex-wrap items-center justify-center gap-3 text-[10px] text-slate-600">
                <span className="font-semibold">PM2.5 (µg/m³):</span>
                <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />≤30</span>
                <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-full bg-lime-500" />31–60</span>
                <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-full bg-yellow-500" />61–90</span>
                <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-full bg-orange-500" />91–120</span>
                <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-full bg-rose-500" />121–250</span>
                <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-full bg-rose-900" />&gt;250</span>
                <span>Faded markers = observations older than 24 hours</span>
              </div>

              <p className="text-[11px] text-slate-500">
                Bubbles show station readings. The smooth heat layer is an IDW estimate between
                non-stale stations, not a sensor measurement; only areas within 6 km of a station
                are shown. Sector groupings are approximate, not official ward boundaries.
              </p>

              <section aria-label="Approximate area summaries">
                <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-700">
                  Approximate area summaries
                </h3>
                <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                  {areaNames.map((area) => {
                    const areaStations = mapData.stations.filter(
                      (station) => getStationArea(station) === area
                    );
                    const currentStations = areaStations.filter((station) => !station.is_stale);
                    const average = currentStations.length
                      ? currentStations.reduce((total, station) => total + station.pm25_ugm3, 0) /
                        currentStations.length
                      : null;
                    return (
                      <div key={area} className="rounded-xl border border-slate-200 bg-white p-3">
                        <div className="flex items-start justify-between gap-2">
                          <strong className="text-xs text-slate-800">{area}</strong>
                          <span className="whitespace-nowrap rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600">
                            {currentStations.length} points
                          </span>
                        </div>
                        <p className="mt-1 text-[11px] text-slate-500">
                          {average === null
                            ? 'No non-stale mapped readings in this sector.'
                            : `Mean of ${currentStations.length} displayed point${currentStations.length === 1 ? '' : 's'}: ${average.toFixed(0)} µg/m³`}
                        </p>
                        {areaStations.some((station) => station.is_stale) && (
                          <p className="mt-1 text-[10px] text-slate-400">
                            Stale markers are excluded from this mean.
                          </p>
                        )}
                      </div>
                    );
                  })}
                </div>
              </section>

              {selectedCell && (
                <div className="flex flex-col justify-between gap-3 rounded-2xl border border-slate-200 bg-slate-50 p-4 text-xs sm:flex-row sm:items-center">
                  <div>
                    <span className="text-[11px] font-bold uppercase text-slate-500">
                      {selectedStation ? 'Selected monitoring station' : 'Selected estimated grid cell'}
                    </span>
                    <div className="mt-0.5 text-sm font-bold text-slate-900">
                      {selectedStation?.name || `${selectedCell.lat}°N, ${selectedCell.lon}°E`} —{' '}
                      <span className="text-brand-700">{selectedCell.category}</span>
                    </div>
                    <p className="mt-0.5 text-slate-500">
                      {selectedStation
                        ? `${selectedStation.lat.toFixed(3)}°N, ${selectedStation.lon.toFixed(3)}°E · ${selectedStation.id}`
                        : `Distance to nearest mapped station: ${selectedCell.distance_to_nearest_station_km} km (${selectedCell.nearest_station_id})`}
                    </p>
                    {selectedStation?.observed_at && (
                      <p className="mt-0.5 text-slate-500">
                        Observed {new Date(selectedStation.observed_at).toLocaleString()}
                        {selectedStation.provider ? ` · Provider: ${selectedStation.provider}` : ''}
                        {selectedStation.license ? ` · License: ${selectedStation.license}` : ''}
                        {selectedStation.attribution ? ` · Attribution: ${selectedStation.attribution}` : ''}
                      </p>
                    )}
                  </div>
                  <div className="text-right">
                    <span className="block text-xs font-medium text-slate-400">
                      {selectedStation?.is_stale
                        ? 'Stale PM2.5 observation'
                        : mapData.data_status === 'demo'
                          ? 'Illustrative PM2.5'
                          : selectedStation
                            ? 'Station PM2.5'
                            : 'Estimated PM2.5'}
                    </span>
                    <span className="text-2xl font-black text-slate-900">
                      {selectedCell.pm25_ugm3}{' '}
                      <span className="text-xs text-slate-500">µg/m³</span>
                    </span>
                  </div>
                </div>
              )}

              {fireError ? (
                <p role="status" className="text-xs text-amber-700">
                  Fire hotspot overlay is unavailable: {fireError}.
                </p>
              ) : (
                <p className="text-xs text-slate-500">
                  Fire overlay: {fireSource}. Thermal detections are not PM2.5 measurements.
                </p>
              )}

              {mapData.stations.length > 0 && (
                <section aria-label="Monitoring stations">
                  <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-700">
                    Monitoring stations ({mapData.stations.length})
                  </h3>
                  <div className="grid grid-cols-2 gap-2 text-[11px] sm:grid-cols-3 lg:grid-cols-4">
                    {mapData.stations.map((station) => (
                      <button
                        key={station.id}
                        type="button"
                        onClick={() => selectStation(station)}
                        className={`rounded-xl border p-2 text-left ${
                          selectedStation?.id === station.id
                            ? 'border-slate-900 bg-slate-100'
                            : 'border-slate-200 bg-white hover:bg-slate-50'
                        }`}
                      >
                        <strong className="block truncate text-slate-900">{station.name}</strong>
                        <span className={`font-bold ${station.is_stale ? 'text-slate-500' : 'text-rose-600'}`}>
                          {station.pm25_ugm3} µg/m³{station.is_stale ? ' · stale' : ''}
                        </span>
                      </button>
                    ))}
                  </div>
                </section>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};
