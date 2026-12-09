/** Types for GET /api/history/index, /api/anomalies/{day}, chunks, and incident (7.12). */

export type ReplaySpeed = 1 | 10 | 60;

export type Gap = {
  from: string;
  to: string;
};

export type AnomalyJam = {
  jam_id: string;
  edge: string;
  from_name: string;
  to_name: string;
  t_start: string;
  t_detect: string;
  /** ISO string or epoch seconds (API may emit either). */
  t_clear: string | number | null;
  n_queued: number;
  lines: string[];
  severity: 'minor' | 'major' | 'critical';
  severity_score: number;
  part_of: string | null;
  kind: string | null;
  area_name: string;
};

export type HistoryDay = {
  day: string;
  partial: boolean;
  door: string | null;
};

export type HistoryIndex = {
  v: 1;
  detector_version: number;
  first_ts: string;
  last_ts: string;
  t0: string;
  step_s: 300;
  n: number[];
  open: number[];
  gaps: Gap[];
  jams: AnomalyJam[];
  days: HistoryDay[];
};

export type AnomalyDay = {
  day: string;
  partial: boolean;
  jams: AnomalyJam[];
  door: string | null;
  gaps: Gap[];
};

export type ChunkVeh = [string, string, string];
export type ChunkF0 = [number, number] | null;
export type ChunkDelta = [number, number, number] | [number, null];

export type Chunk = {
  v: 1;
  day: string;
  start: string;
  step_s: number;
  veh: ChunkVeh[];
  f0: ChunkF0[];
  d: ChunkDelta[][];
};

export type IncidentFile = {
  jam_id: string;
  mode: 'live' | 'replay';
  kind: string | null;
  jam_key: string;
  from_name: string;
  to_name: string;
  lat: number;
  lon: number;
  t_start: string;
  t_detect: string;
  /** ISO string or epoch seconds (API may emit either). */
  t_clear: string | number | null;
  severity: { level: 'minor' | 'major' | 'critical'; score: number };
  part_of: string | null;
  area: { name: string; key: string } | null;
  observed: {
    ts: string;
    n_queued: number;
    vehicles: string[];
    lines: string[];
  }[];
  forecasts: {
    asof: string;
    delay_source: string;
    frames: {
      plus_min: number;
      held: number;
      edges: string[];
      lines: string[];
      queue_m: number;
      modelled: boolean;
    }[];
  }[];
};

export type ReplayVehicle = {
  vehicle_id: string;
  line: string;
  lat: number;
  lon: number;
};

export type HonestyKind = 'gap' | 'before_first' | null;
