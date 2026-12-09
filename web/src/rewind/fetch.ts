/** Own fetchers for rewinder routes (7.12). Same-origin relative URLs only. */

import type { AnomalyDay, Chunk, HistoryIndex, IncidentFile } from './types';

export class RewindFetchError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(path, { credentials: 'same-origin' });
  if (!res.ok) {
    throw new RewindFetchError(res.status, `${path} → ${res.status}`);
  }
  return (await res.json()) as T;
}

/** GET /api/history/index — whole recording bins, gaps, doors. */
export function fetchHistoryIndex(): Promise<HistoryIndex> {
  return getJson<HistoryIndex>('/api/history/index');
}

/** GET /api/anomalies/{day} — day jams, door, gaps[]. */
export function fetchAnomalies(day: string): Promise<AnomalyDay> {
  return getJson<AnomalyDay>(`/api/anomalies/${encodeURIComponent(day)}`);
}

/**
 * GET /chunks/v1/{day}/{HHMM}.json.gz
 * Browser unpacks Content-Encoding: gzip.
 */
export function fetchChunk(day: string, hhmm: string): Promise<Chunk> {
  return getJson<Chunk>(`/chunks/v1/${encodeURIComponent(day)}/${encodeURIComponent(hhmm)}.json.gz`);
}

/**
 * GET /api/incident/{jam_id}
 * `>` → %3E, `@` → %40 (conventions.md).
 */
export function fetchIncident(jamId: string): Promise<IncidentFile> {
  const encoded = encodeJamId(jamId);
  return getJson<IncidentFile>(`/api/incident/${encoded}`);
}

export function encodeJamId(jamId: string): string {
  return jamId.replace(/>/g, '%3E').replace(/@/g, '%40');
}

/** In-memory chunk cache keyed by day+HHMM. */
const chunkCache = new Map<string, Promise<Chunk>>();

export function fetchChunkCached(day: string, hhmm: string): Promise<Chunk> {
  const key = `${day}/${hhmm}`;
  let p = chunkCache.get(key);
  if (!p) {
    p = fetchChunk(day, hhmm).catch((err) => {
      chunkCache.delete(key);
      throw err;
    });
    chunkCache.set(key, p);
  }
  return p;
}

export function clearChunkCache(): void {
  chunkCache.clear();
}
