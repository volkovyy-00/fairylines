/** Same-origin relative fetches for 7.9. Path-keyed; never a query string on live file. */

import { encodeJamId, encodeTarget } from './format';
import type {
  AnomalyDay,
  ClosureResponse,
  HistoryIndex,
  JamFile,
  LiveFile,
  LiveIncidents,
  Preset,
  PresetList,
  Stats,
} from './types';

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(path, { credentials: 'same-origin' });
  if (!res.ok) {
    const err = new Error(`${path} → ${res.status}`) as Error & { status: number };
    err.status = res.status;
    throw err;
  }
  return res.json() as Promise<T>;
}

async function getJsonGz<T>(path: string): Promise<T> {
  const res = await fetch(path, { credentials: 'same-origin' });
  if (!res.ok) {
    const err = new Error(`${path} → ${res.status}`) as Error & { status: number };
    err.status = res.status;
    throw err;
  }
  const buf = await res.arrayBuffer();
  // Browsers decompress Content-Encoding: gzip automatically; if already JSON text, decode.
  const text = new TextDecoder().decode(buf);
  try {
    return JSON.parse(text) as T;
  } catch {
    // Rare: raw gzip body without Content-Encoding (dev mock). Decompress if available.
    if (typeof DecompressionStream !== 'undefined') {
      const ds = new DecompressionStream('gzip');
      const stream = new Blob([buf]).stream().pipeThrough(ds);
      const out = await new Response(stream).text();
      return JSON.parse(out) as T;
    }
    throw new Error(`${path}: could not parse body`);
  }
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

export function fetchLiveFile(): Promise<LiveFile> {
  return getJsonGz('/live/latest.json.gz');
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
