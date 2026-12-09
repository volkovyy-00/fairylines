/** Same-origin relative fetches for 7.9. Path-keyed; never a query string on live file. */

import { encodeJamId, encodeTarget } from './format';
import type {
  AnomalyDay,
  ClosureResponse,
  HistoryIndex,
  JamFile,
  LiveField,
  LiveFile,
  LiveIncidents,
  LiveVehicle,
  Preset,
  PresetList,
  Stats,
} from './types';
import { LIVE_FIELDS } from './types';

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(path, { credentials: 'same-origin' });
  if (!res.ok) {
    const err = new Error(`${path} → ${res.status}`) as Error & { status: number };
    err.status = res.status;
    throw err;
  }
  return res.json() as Promise<T>;
}

/**
 * Parse JSON that may arrive as:
 * - browser-decompressed Content-Encoding: gzip (plain JSON bytes), or
 * - raw gzip without Content-Encoding (dev/mocks), or
 * - plain JSON with no encoding.
 * Never assume the body is gzip just because the path ends in .gz.
 */
async function getJsonGz<T>(path: string): Promise<T> {
  const res = await fetch(path, { credentials: 'same-origin' });
  if (!res.ok) {
    const err = new Error(`${path} → ${res.status}`) as Error & { status: number };
    err.status = res.status;
    throw err;
  }
  const buf = await res.arrayBuffer();
  const bytes = new Uint8Array(buf);
  const looksGzip = bytes.length >= 2 && bytes[0] === 0x1f && bytes[1] === 0x8b;
  if (looksGzip && typeof DecompressionStream !== 'undefined') {
    const ds = new DecompressionStream('gzip');
    const stream = new Blob([buf]).stream().pipeThrough(ds);
    const out = await new Response(stream).text();
    return JSON.parse(out) as T;
  }
  const text = new TextDecoder().decode(buf);
  try {
    return JSON.parse(text) as T;
  } catch {
    throw new Error(`${path}: could not parse body`);
  }
}

type WireLiveFile = {
  ts: string;
  mode: 'LIVE' | 'REPLAY';
  fields?: readonly string[];
  v: unknown[];
};

/** Expand openapi columnar `fields` + `v` rows into LiveVehicle objects. */
export function decodeLiveFile(raw: WireLiveFile): LiveFile {
  const fields = (raw.fields?.length ? raw.fields : LIVE_FIELDS) as readonly LiveField[];
  const idx = Object.fromEntries(fields.map((f, i) => [f, i])) as Record<
    LiveField,
    number
  >;
  const v: LiveVehicle[] = raw.v.map((row) => {
    if (row && !Array.isArray(row) && typeof row === 'object') {
      const o = row as Partial<LiveVehicle>;
      return {
        vehicle_id: String(o.vehicle_id ?? ''),
        route_id: String(o.route_id ?? ''),
        trip_id: String(o.trip_id ?? ''),
        lat: Number(o.lat),
        lon: Number(o.lon),
        bearing: o.bearing == null ? null : Number(o.bearing),
        delay_s: o.delay_s == null ? null : Number(o.delay_s),
        fix_ts: Number(o.fix_ts),
      };
    }
    const r = row as unknown[];
    const bearing = r[idx.bearing];
    const delay = r[idx.delay_s];
    return {
      vehicle_id: String(r[idx.vehicle_id] ?? ''),
      route_id: String(r[idx.route_id] ?? ''),
      trip_id: String(r[idx.trip_id] ?? ''),
      lat: Number(r[idx.lat]),
      lon: Number(r[idx.lon]),
      bearing: bearing == null ? null : Number(bearing),
      delay_s: delay == null ? null : Number(delay),
      fix_ts: Number(r[idx.fix_ts]),
    };
  });
  return { ts: raw.ts, mode: raw.mode, fields, v };
}

export function fetchLiveIncidents(): Promise<LiveIncidents> {
  return getJson('/api/incidents/live');
}

export function fetchStats(): Promise<Stats> {
  return getJson('/api/stats');
}

export function fetchIncident(jamId: string): Promise<JamFile> {
  return getJson(`/api/incident/${encodeJamId(jamId)}`);
}

export function fetchPresets(): Promise<Preset[]> {
  return getJson<PresetList | Preset[]>('/api/presets').then((body) =>
    Array.isArray(body) ? body : body.presets,
  );
}

export function fetchHistoryIndex(): Promise<HistoryIndex> {
  return getJsonGz('/api/history/index');
}

export function fetchAnomalies(day: string): Promise<AnomalyDay> {
  return getJson(`/api/anomalies/${day}`);
}

export async function fetchLiveFile(): Promise<LiveFile> {
  const raw = await getJsonGz<WireLiveFile>('/live/latest.json.gz');
  return decodeLiveFile(raw);
}

/**
 * Closure: on 400 t_out_of_range retry once with `now`.
 * On 429/503 fall back to nearest cached scenario (caller holds cache).
 */
export async function fetchClosure(
  t: string,
  target: string,
  minutes: number,
): Promise<ClosureResponse> {
  const path = (mark: string) =>
    `/api/closure/${mark}/${encodeTarget(target)}/${minutes}`;
  try {
    return await getJson<ClosureResponse>(path(t));
  } catch (e) {
    const status = (e as { status?: number }).status;
    if (status === 400 && t !== 'now') {
      return getJson<ClosureResponse>(path('now'));
    }
    throw e;
  }
}
