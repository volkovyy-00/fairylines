/** Mirrors contracts/design/map-api.ts (read-only contract; types live here for Vite). */

export type LatLon = { lat: number; lon: number };
export type Padding = { top: number; right: number; bottom: number; left: number };
export type Bounds = { sw: LatLon; ne: LatLon };
export type MapMode = 'phone' | 'desktop';
export type DataMode = 'LIVE' | 'REPLAY';
export type VehicleState = 'MOVING' | 'STANDING' | 'STALLED' | 'NO_SIGNAL';

export interface MapVehicle {
  vehicle_id: string;
  line: string;
  lat: number;
  lon: number;
  bearing: number | null;
  state: VehicleState;
}
export interface VehicleFrame {
  mode: DataMode;
  ts: string;
  vehicles: MapVehicle[];
  flags: { vehicle_id: string; line: string; kind: 'lone_tram' }[];
}
export interface MapJam {
  jam_id: string;
  edge: string;
  severity: 'minor' | 'major' | 'critical';
  lat: number;
  lon: number;
  area_name: string;
  member_ids: string[];
  state: 'open' | 'clearing' | 'cleared';
}
export interface SnowdriftStep {
  plus_min: number;
  edges: { edge: string; held: number | null; plus_min: number }[];
  held: number;
  lines: string[];
  /** Closure only: modelled queue length in metres (held × spacing). */
  queue_m?: number;
}
export interface SnowdriftInput {
  source: 'forecast' | 'closure';
  blocked_edges: string[];
  step: SnowdriftStep;
  labels: { plus_min: number; held: number; edge: string }[];
}
export type BlockTarget =
  | { kind: 'edge'; key: string }
  | { kind: 'stop_area'; key: string };
export type Selection = { kind: 'jam'; id: string } | { kind: 'stop'; id: string } | null;

/** REPLAY bulbs: jams active at the replayed time (LIVE uses open detector jams only). */
export interface BlownBulbMark {
  jam_id: string;
  edge: string;
  count: number;
  featured?: boolean;
  label?: string | null;
  /** Optional placement when edge is missing from today's topology. */
  lat?: number;
  lon?: number;
}

export interface MapEvents {
  ready: undefined;
  unavailable: { reason: string };
  'tap-stop': { stop_id: string; area_key: string };
  'tap-edge': { edge: string };
  'tap-jam': { jam_id: string };
  'tap-empty': undefined;
  degraded: { fps: number };
}

export interface Topology {
  stops: { id: string; name: string; area_key: string; lat: number; lon: number }[];
  edges: {
    id: string;
    from: string;
    to: string;
    from_name: string;
    to_name: string;
    lines: string[];
  }[];
}

export interface MapApi {
  topology(): Topology | null;
  setVehicles(frame: VehicleFrame, opts: { slideMs: number }): void;
  setJams(jams: MapJam[]): void;
  /** REPLAY: bulbs for jams open at replayed time; [] clears (LIVE leaves empty). */
  setBlownBulbs(marks: BlownBulbMark[]): void;
  setSnowdrift(input: SnowdriftInput | null): void;
  setBlock(target: BlockTarget | null): void;
  setSelection(sel: Selection): void;
  /** Dim live tram sparks while WHAT-IF freezes the frame. */
  setTramDim(on: boolean): void;
  setDataMode(mode: DataMode): void;
  setReducedMotion(on: boolean): void;
  fitStop(areaKey: string, padding: Padding): void;
  fitNetwork(padding: Padding): void;
  fitBounds(bounds: Bounds, padding: Padding, maxZoom?: number): void;
  flyTo(center: LatLon, zoom: number): void;
  pause(): void;
  resume(): void;
  on<K extends keyof MapEvents>(event: K, cb: (payload: MapEvents[K]) => void): () => void;
  destroy(): void;
}
