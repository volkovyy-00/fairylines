import type { Topology as PublicTopology } from './api-types';

/** Full /api/topology edge with geom (map-internal; not exposed via MapApi.topology). */
export type TopoEdge = {
  id: string;
  from: string;
  to: string;
  from_name: string;
  to_name: string;
  lines: string[];
  length_m: number;
  geom: [number, number][]; // [lat, lon]
};

export type TopoStop = {
  id: string;
  name: string;
  area_key: string;
  lat: number;
  lon: number;
};

export type FullTopology = {
  service_date: string;
  spacing_m: number;
  stops: TopoStop[];
  edges: TopoEdge[];
};

export type StopBulb = {
  id: string;
  area_key: string;
  name: string;
  stop_ids: string[];
  lat: number;
  lon: number;
  rank: number;
  minZoom: number;
};

export type FillerBulb = {
  id: string;
  edge: string;
  lat: number;
  lon: number;
  i: number;
};

export function toPublicTopology(t: FullTopology): PublicTopology {
  return {
    stops: t.stops.map((s) => ({
      id: s.id,
      name: s.name,
      area_key: s.area_key,
      lat: s.lat,
      lon: s.lon,
    })),
    edges: t.edges.map((e) => ({
      id: e.id,
      from: e.from,
      to: e.to,
      from_name: e.from_name,
      to_name: e.to_name,
      lines: e.lines,
    })),
  };
}
