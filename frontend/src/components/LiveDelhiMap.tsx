import { useEffect, useRef, type FC } from 'react';
import {
  Map as MapLibreMap,
  NavigationControl,
  type ExpressionSpecification,
  type GeoJSONSource,
  type ImageSource,
  type MapLayerMouseEvent,
  setWorkerUrl,
} from 'maplibre-gl';
import type { FeatureCollection, Point } from 'geojson';
import mapWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import 'maplibre-gl/dist/maplibre-gl.css';

setWorkerUrl(mapWorkerUrl);

export interface DelhiMapStation {
  id: string;
  name: string;
  lat: number;
  lon: number;
  pm25_ugm3: number;
  observed_at?: string | null;
  is_stale?: boolean;
  provider?: string | null;
  license?: string | null;
  attribution?: string | null;
}

export interface DelhiGridCell {
  lat: number;
  lon: number;
  pm25_ugm3: number;
  distance_to_nearest_station_km: number;
  nearest_station_id: string;
  is_extrapolated: boolean;
  category: string;
}

interface BoundingBox {
  min_lat: number;
  min_lon: number;
  max_lat: number;
  max_lon: number;
}

interface FireHotspot {
  lat: number;
  lon: number;
  confidence: string;
}

interface StationProperties {
  id: string;
  name: string;
  pm25: number;
  stale: boolean;
}

interface GridHitProperties {
  lat: number;
  lon: number;
}

interface Props {
  stations: DelhiMapStation[];
  grid: DelhiGridCell[];
  boundingBox: BoundingBox;
  hotspots: FireHotspot[];
  view: 'areas' | 'heatmap';
  onSelectStation: (station: DelhiMapStation) => void;
  onSelectCell: (cell: DelhiGridCell) => void;
}

const pm25Color: ExpressionSpecification = [
  'step',
  ['get', 'pm25'],
  '#22c55e',
  30,
  '#84cc16',
  60,
  '#eab308',
  90,
  '#f97316',
  120,
  '#ef4444',
  250,
  '#881337',
];
const tileUrl =
  import.meta.env.VITE_MAP_TILE_URL || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
const tileAttribution =
  import.meta.env.VITE_MAP_ATTRIBUTION ||
  '<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">© OpenStreetMap contributors</a>';

const makeStationFeatures = (
  stations: DelhiMapStation[]
): FeatureCollection<Point, StationProperties> => ({
  type: 'FeatureCollection',
  features: stations.map((station) => ({
    type: 'Feature',
    geometry: {
      type: 'Point',
      coordinates: [station.lon, station.lat],
    },
    properties: {
      id: station.id,
      name: station.name,
      pm25: station.pm25_ugm3,
      stale: Boolean(station.is_stale),
    },
  })),
});

const makeGridHitFeatures = (
  cells: DelhiGridCell[]
): FeatureCollection<Point, GridHitProperties> => ({
  type: 'FeatureCollection',
  features: cells.map((cell) => ({
    type: 'Feature',
    geometry: { type: 'Point', coordinates: [cell.lon, cell.lat] },
    properties: { lat: cell.lat, lon: cell.lon },
  })),
});

const heatStops = [
  { value: 0, color: [34, 197, 94] },
  { value: 30, color: [132, 204, 22] },
  { value: 60, color: [234, 179, 8] },
  { value: 90, color: [249, 115, 22] },
  { value: 120, color: [239, 68, 68] },
  { value: 250, color: [136, 19, 55] },
];

const paddedHeatBounds = (bounds: BoundingBox): BoundingBox => ({
  min_lat: bounds.min_lat - 0.06,
  min_lon: bounds.min_lon - 0.07,
  max_lat: bounds.max_lat + 0.06,
  max_lon: bounds.max_lon + 0.07,
});

const makeHeatImage = (stations: DelhiMapStation[], bounds: BoundingBox): string => {
  const width = 512;
  const height = 512;
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext('2d');
  const activeStations = stations.filter((station) => !station.is_stale);
  if (!context || activeStations.length === 0) return canvas.toDataURL();

  const imageBounds = paddedHeatBounds(bounds);
  const image = context.createImageData(width, height);

  for (let y = 0; y < height; y += 1) {
    const lat =
      imageBounds.max_lat -
      (y / (height - 1)) * (imageBounds.max_lat - imageBounds.min_lat);
    const latitudeScale = 111.32;
    const longitudeScale = latitudeScale * Math.cos((lat * Math.PI) / 180);

    for (let x = 0; x < width; x += 1) {
      const lon =
        imageBounds.min_lon +
        (x / (width - 1)) * (imageBounds.max_lon - imageBounds.min_lon);
      let totalWeight = 0;
      let weightedValue = 0;
      let nearestDistanceKm = Number.POSITIVE_INFINITY;
      for (const station of activeStations) {
        const dx = (lon - station.lon) * longitudeScale;
        const dy = (lat - station.lat) * latitudeScale;
        const distanceSquared = dx * dx + dy * dy;
        const distanceKm = Math.sqrt(distanceSquared);
        nearestDistanceKm = Math.min(nearestDistanceKm, distanceKm);
        if (distanceKm > 6) continue;
        if (distanceSquared < 0.0001) {
          weightedValue = station.pm25_ugm3;
          totalWeight = 1;
          break;
        }
        const weight = 1 / distanceSquared;
        weightedValue += station.pm25_ugm3 * weight;
        totalWeight += weight;
      }
      if (totalWeight === 0) continue;

      const value = weightedValue / totalWeight;
      const stopIndex = heatStops.findIndex((stop) => stop.value >= value);
      const upperIndex = stopIndex < 0 ? heatStops.length - 1 : Math.max(1, stopIndex);
      const upper = heatStops[upperIndex];
      const lower = heatStops[Math.max(0, upperIndex - 1)];
      const fraction = Math.max(
        0,
        Math.min(1, (value - lower.value) / (upper.value - lower.value))
      );
      const pixel = (y * width + x) * 4;
      for (let channel = 0; channel < 3; channel += 1) {
        image.data[pixel + channel] = Math.round(
          lower.color[channel] + (upper.color[channel] - lower.color[channel]) * fraction
        );
      }
      const edgeFade = Math.max(0, Math.min(1, (6 - nearestDistanceKm) / 2));
      image.data[pixel + 3] = Math.round(185 * edgeFade);
    }
  }

  context.putImageData(image, 0, 0);
  return canvas.toDataURL();
};

const heatImageCoordinates = (
  bounds: BoundingBox
): [[number, number], [number, number], [number, number], [number, number]] => {
  const imageBounds = paddedHeatBounds(bounds);
  return [
    [imageBounds.min_lon, imageBounds.max_lat],
    [imageBounds.max_lon, imageBounds.max_lat],
    [imageBounds.max_lon, imageBounds.min_lat],
    [imageBounds.min_lon, imageBounds.min_lat],
  ];
};

const makeHotspotFeatures = (
  hotspots: FireHotspot[]
): FeatureCollection<Point, FireHotspot> => ({
  type: 'FeatureCollection',
  features: hotspots.map((hotspot) => ({
    type: 'Feature',
    geometry: {
      type: 'Point',
      coordinates: [hotspot.lon, hotspot.lat],
    },
    properties: hotspot,
  })),
});

export const LiveDelhiMap: FC<Props> = ({
  stations,
  grid,
  boundingBox,
  hotspots,
  view,
  onSelectStation,
  onSelectCell,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const latestPropsRef = useRef({
    stations,
    grid,
    boundingBox,
    hotspots,
    view,
    onSelectStation,
    onSelectCell,
  });

  latestPropsRef.current = {
    stations,
    grid,
    boundingBox,
    hotspots,
    view,
    onSelectStation,
    onSelectCell,
  };

  useEffect(() => {
    if (!containerRef.current) return;

    const map = new MapLibreMap({
      container: containerRef.current,
      style: {
        version: 8,
        sources: {
          osm: {
            type: 'raster',
            tiles: [tileUrl],
            tileSize: 256,
            attribution: tileAttribution,
          },
        },
        layers: [{ id: 'osm-tiles', type: 'raster', source: 'osm' }],
      },
      center: [
        (boundingBox.min_lon + boundingBox.max_lon) / 2,
        (boundingBox.min_lat + boundingBox.max_lat) / 2,
      ],
      zoom: 9.5,
      minZoom: 8,
      maxZoom: 17,
      attributionControl: { compact: false },
    });
    mapRef.current = map;
    map.addControl(new NavigationControl({ showCompass: false }), 'top-right');

    map.once('load', () => {
      const current = latestPropsRef.current;
      map.addSource('pm25-heat-image', {
        type: 'image',
        url: makeHeatImage(current.stations, current.boundingBox),
        coordinates: heatImageCoordinates(current.boundingBox),
      });
      map.addSource('pm25-grid-hit-area', {
        type: 'geojson',
        data: makeGridHitFeatures(current.grid),
      });
      map.addLayer({
        id: 'pm25-heat-image',
        type: 'raster',
        source: 'pm25-heat-image',
        layout: { visibility: current.view === 'heatmap' ? 'visible' : 'none' },
        paint: {
          'raster-opacity': 0.88,
          'raster-resampling': 'linear',
        },
      });
      map.addSource('pm25-stations', {
        type: 'geojson',
        data: makeStationFeatures(current.stations),
      });
      map.addLayer({
        id: 'pm25-station-circles',
        type: 'circle',
        source: 'pm25-stations',
        paint: {
          'circle-color': pm25Color,
          'circle-radius': [
            'interpolate',
            ['linear'],
            ['get', 'pm25'],
            0,
            8,
            60,
            11,
            120,
            14,
            250,
            18,
            500,
            22,
          ],
          'circle-opacity': ['case', ['get', 'stale'], 0.38, 0.92],
          'circle-stroke-color': '#ffffff',
          'circle-stroke-width': 2,
        },
      });
      map.addLayer({
        id: 'pm25-grid-hit-area',
        type: 'circle',
        source: 'pm25-grid-hit-area',
        layout: { visibility: current.view === 'heatmap' ? 'visible' : 'none' },
        paint: { 'circle-radius': 14, 'circle-opacity': 0.01 },
      });
      map.addLayer({
        id: 'pm25-station-labels',
        type: 'symbol',
        source: 'pm25-stations',
        minzoom: 11,
        layout: {
          'text-field': ['get', 'name'],
          'text-size': 11,
          'text-offset': [0, 1.4],
          'text-anchor': 'top',
          'text-max-width': 12,
        },
        paint: {
          'text-color': '#0f172a',
          'text-halo-color': '#ffffff',
          'text-halo-width': 1.5,
        },
      });
      map.addSource('fire-hotspots', {
        type: 'geojson',
        data: makeHotspotFeatures(current.hotspots),
      });
      map.addLayer({
        id: 'fire-hotspot-circles',
        type: 'circle',
        source: 'fire-hotspots',
        paint: {
          'circle-radius': 5,
          'circle-color': '#f97316',
          'circle-stroke-color': '#ffffff',
          'circle-stroke-width': 1,
        },
      });

      map.on('click', 'pm25-station-circles', (event: MapLayerMouseEvent) => {
        const id = event.features?.[0]?.properties?.id;
        const station = latestPropsRef.current.stations.find(
          (item) => item.id === String(id)
        );
        if (station) latestPropsRef.current.onSelectStation(station);
      });
      map.on('click', 'pm25-grid-hit-area', (event: MapLayerMouseEvent) => {
        const properties = event.features?.[0]?.properties;
        if (!properties) return;
        const cell = latestPropsRef.current.grid.find(
          (item) => item.lat === Number(properties.lat) && item.lon === Number(properties.lon)
        );
        if (cell) latestPropsRef.current.onSelectCell(cell);
      });
      for (const layer of ['pm25-station-circles', 'pm25-grid-hit-area', 'fire-hotspot-circles']) {
        map.on('mouseenter', layer, () => {
          map.getCanvas().style.cursor = 'pointer';
        });
        map.on('mouseleave', layer, () => {
          map.getCanvas().style.cursor = '';
        });
      }
    });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [
    boundingBox.min_lat,
    boundingBox.min_lon,
    boundingBox.max_lat,
    boundingBox.max_lon,
  ]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const updateData = () => {
      const stationsSource = map.getSource('pm25-stations') as GeoJSONSource | undefined;
      const hotspotSource = map.getSource('fire-hotspots') as GeoJSONSource | undefined;
      const heatSource = map.getSource('pm25-heat-image') as ImageSource | undefined;
      stationsSource?.setData(makeStationFeatures(stations));
      hotspotSource?.setData(makeHotspotFeatures(hotspots));
      heatSource?.updateImage({
        url: makeHeatImage(stations, boundingBox),
        coordinates: heatImageCoordinates(boundingBox),
      });
      const hitAreaSource = map.getSource('pm25-grid-hit-area') as GeoJSONSource | undefined;
      hitAreaSource?.setData(makeGridHitFeatures(grid));
      if (map.getLayer('pm25-heat-image')) {
        map.setLayoutProperty('pm25-heat-image', 'visibility', view === 'heatmap' ? 'visible' : 'none');
      }
      if (map.getLayer('pm25-grid-hit-area')) {
        map.setLayoutProperty('pm25-grid-hit-area', 'visibility', view === 'heatmap' ? 'visible' : 'none');
      }
    };
    if (map.isStyleLoaded()) {
      updateData();
    } else {
      map.once('load', updateData);
    }
  }, [stations, grid, boundingBox, hotspots, view]);

  return (
    <div
      ref={containerRef}
      role="application"
      aria-label={`Interactive OpenStreetMap of Delhi NCR with ${stations.length} PM2.5 monitoring locations`}
      className="h-[360px] w-full overflow-hidden rounded-2xl border border-slate-200 bg-slate-100"
    />
  );
};
