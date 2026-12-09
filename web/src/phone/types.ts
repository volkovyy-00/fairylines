/** API and UI types for 7.9 Phone App. Shapes match contracts/schemas and openapi.yaml. */

export type SeverityLevel = 'minor' | 'major' | 'critical';
export type DetectorState = 'INCIDENT' | 'GROWING' | 'CLEARING' | 'CLEARED';
export type JamKind = 'betterstack' | 'replayed_detection' | 'dry_run' | 'failed' | null;
export type JamMode = 'live' | 'replay';
export type LeadOutcome = 'A' | 'B' | 'R' | 'C' | 'D';
export type SheetHeight = 'peek' | 'half' | 'full';

export interface LiveJam {
  jam_id: string;
  state: DetectorState;
  edge: string;
  from_name: string;
  to_name: string;
  area_name: string;
  lat: number;
  lon: number;
  t_start: string;
  t_detect: string;
  t_clear: string | null;
  n_queued: number;
  lines: string[];
  severity: SeverityLevel;
  severity_score: number;
  part_of: string | null;
  members: string[];
  kind: JamKind;
  mode: JamMode;
  incident_id: string | null;
}

export interface TramFlag {
  vehicle_id: string;
  line: string;
  lat: number;
  lon: number;
  since_ts: string;
  still_s: number;
  jam_key: string;
}

export interface LiveIncidents {
  ts: string;
  feed_ok: boolean;
  detector_version: number;
  jams: LiveJam[];
  watch: { edge: string; vehicle_id: string }[];
  no_signal: string[];
  bus_stalled: string[];
  tram_flags: TramFlag[];
}

export interface Official {
  alert_id: string | null;
  first_seen: string | null;
  alert_start: number | null;
  match: 'stop' | 'line' | null;
  outcome: LeadOutcome;
  lead_min: number | null;
  lead_s: number | null;
}

export interface BetterStackAnswer {
  incident_id: string | null;
  url: string | null;
  status: string;
  created_at: string;
  resolved_at: string | null;
  http: number;
  error: string | null;
}

export interface ObservedMinute {
  ts: string;
  n_queued: number;
  vehicles: string[];
  lines: string[];
}

export interface ForecastFrame {
  plus_min: 0 | 10 | 20 | 30;
  held: number;
  edges: string[];
  lines: string[];
  queue_m: number;
}

export interface Forecast {
  asof: string;
  delay_source: 'live' | 'timetable';
  frames: ForecastFrame[];
}

export interface Message {
  ts: string;
  type: 'create' | 'resolve';
  title: string;
  body: string;
  sent: boolean;
}

export interface JamArea {
  name: string;
  jam_ids: string[];
  trams_n: number;
  lines: string[];
}

export interface JamFile {
  jam_id: string;
  jam_key: string;
  kind: JamKind;
  mode: JamMode;
  detector_version: number;
  from_name: string;
  to_name: string;
  lat: number;
  lon: number;
  t_start: string;
  t_detect: string;
  t_clear: string | null;
  severity: { score: number; level: SeverityLevel };
  part_of: string | null;
  area: JamArea | null;
  transitions: { ts: string; state: string; signals: string[] }[];
  observed: ObservedMinute[];
  forecasts: Forecast[];
  messages: Message[];
  official: Official | null;
  betterstack: BetterStackAnswer | null;
}

export interface Stats {
  snapshots: number;
  positions: number;
  stop_updates: number;
  trips: number;
  days: number;
  jams: number;
  lead: { median_min: number | null; n_with_alert: number; n_jams: number };
  jams_per_day: unknown[];
  jams_per_day_max: number | null;
  first_ts: string | null;
  last_ts: string | null;
  build: unknown;
  detector_version: number;
  feed_ok: boolean;
  featured_jam_id: string | null;
  betterstack: {
    autopost: boolean;
    dry_run: boolean;
    paused: boolean;
    open_n: number;
    breaker_tripped: boolean;
  };
}

export interface Preset {
  id: string;
  label: string;
  target_kind: 'edge';
  target: string;
  minutes: 10 | 20 | 30 | 60;
  trams_per_h: number;
  lines_n: number;
}

export interface PresetList {
  presets: Preset[];
}

export interface ClosureFrame {
  m: number;
  held: number;
  /** Pairs `[edge_id, held_n]` per openapi ClosureFrame. */
  edges: [string, number][];
  lines: string[];
  queue_m: number;
}

export interface ClosureResponse {
  t: string;
  target: string;
  target_kind: 'edge' | 'stop_area';
  block_min: 10 | 20 | 30 | 60;
  modelled: true;
  delay_source: 'live' | 'timetable';
  blocked_edges: string[];
  frames: ClosureFrame[];
  null_check: { added_delay_min: 0 };
}

export interface HistoryJamMark {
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
  severity: SeverityLevel;
  severity_score: number;
  part_of: string | null;
  kind: JamKind;
  area_name: string;
}

export interface AreaJamDot {
  jam_id: string;
  t_detect: string;
  area_name: string;
}

export interface HistoryIndex {
  v: 1;
  detector_version: number;
  first_ts: string;
  last_ts: string;
  t0: string;
  step_s: 300;
  n: number[];
  open: number[];
  gaps: { from: string; to: string }[];
  jams: HistoryJamMark[];
  days: { day: string; partial: boolean; door: string | null }[];
}

export interface AnomalyDay {
  day: string;
  jams: HistoryJamMark[];
  gaps: { from: string; to: string }[];
  door: string | null;
}

/** Live file vehicle row (subset). */
/** One decoded live row. Wire format is columnar (`fields` + `v` arrays); see openapi LiveFile. */
export interface LiveVehicle {
  vehicle_id: string;
  route_id: string;
  trip_id: string;
  lat: number;
  lon: number;
  bearing: number | null;
  delay_s: number | null;
  fix_ts: number;
}

export const LIVE_FIELDS = [
  'vehicle_id',
  'route_id',
  'trip_id',
  'lat',
  'lon',
  'bearing',
  'delay_s',
  'fix_ts',
] as const;

export type LiveField = (typeof LIVE_FIELDS)[number];

export interface LiveFile {
  mode: 'LIVE' | 'REPLAY';
  ts: string;
  /** Column order of each `v` row on the wire; kept after decode for honesty. */
  fields: readonly LiveField[];
  /** Decoded object rows (never raw wire arrays). */
  v: LiveVehicle[];
}

export const PINNED_PRESET_ID = 'trunk-karlovo-moran';
export const WEBGL2_FALLBACK =
  'This browser cannot draw the map. Open the link in Chrome or Safari.';
