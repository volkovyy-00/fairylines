import markets from './markets-data';

import type { FeatureCollection, Geometry } from './geojson';
/** Christmas market pins; GeoJSON [lon, lat], no toLngLat. */
export function marketsGeoJSON(): FeatureCollection {
  return {
    type: 'FeatureCollection',
    features: markets.features.map((f) => ({
      type: 'Feature' as const,
      properties: {
        id: f.properties.id,
        name: f.properties.name,
      },
      geometry: f.geometry as Geometry,
    })),
  };
}
