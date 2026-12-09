/**
 * REPLAY jam bulbs: jams that were open at the replayed instant.
 * LIVE uses only the live detector open set (setJams) — never this list.
 * Featured door stays a sheet hero button, not a pulsing LIVE bulb.
 */

import { fmtDMon, fmtHm, pragueParts, parseTs } from './format';

export const BLOWN_WINDOW_DAYS = 10;
/** Jump (no tween) when a matched vehicle moved farther than this. */
export const TRAM_JUMP_M = 300;

export type ReplayJamSource = {
  jam_id: string;
  edge: string;
  t_start: string;
  t_detect: string;
  /** ISO string, epoch seconds/ms, or null while still open. */
  t_clear: string | number | null;
  lat?: number;
  lon?: number;
};

export type ReplayBulbMark = {
  jam_id: string;
  edge: string;
  count: number;
  t_detect: string;
  t_start: string;
  featured: boolean;
  label: string | null;
  lat?: number;
  lon?: number;
};

/** Parse ISO / epoch-seconds / epoch-ms to epoch ms. */
export function jamTimeMs(value: string | number | Date | null | undefined): number {
  if (value == null) return NaN;
  if (value instanceof Date) return value.getTime();
  if (typeof value === 'number') {
    if (!Number.isFinite(value)) return NaN;
    // Seconds vs ms: detector clears are epoch seconds (~1.7e9).
    return value < 1e12 ? value * 1000 : value;
  }
  const trimmed = value.trim();
  if (/^\d+(\.\d+)?$/.test(trimmed)) {
    const n = Number(trimmed);
    if (!Number.isFinite(n)) return NaN;
    return n < 1e12 ? n * 1000 : n;
  }
  const ms = Date.parse(trimmed);
  return Number.isFinite(ms) ? ms : NaN;
}

/** True when jam covers `atMs` (t_start ≤ at < t_clear, or still open). */
export function jamActiveAt(
  jam: { t_start: string; t_clear: string | number | null },
  atMs: number,
): boolean {
  if (!Number.isFinite(atMs)) return false;
  const start = jamTimeMs(jam.t_start);
  if (!Number.isFinite(start) || atMs < start) return false;
  if (jam.t_clear == null) return true;
  const clear = jamTimeMs(jam.t_clear);
  if (!Number.isFinite(clear)) return true;
  return atMs < clear;
}

/** Prague calendar YYYY-MM-DD. */
export function pragueDayKey(isoOrDate: string | Date): string {
  const d = typeof isoOrDate === 'string' ? parseTs(isoOrDate) : isoOrDate;
  const p = pragueParts(d);
  const mo = String(p.mo + 1).padStart(2, '0');
  const day = String(p.day).padStart(2, '0');
  return `${p.y}-${mo}-${day}`;
}

/** Inclusive window of the last `days` Prague calendar days ending at `now`. */
export function lastPragueDays(now: Date, days: number): Set<string> {
  const out = new Set<string>();
  for (let i = 0; i < days; i++) {
    const t = new Date(now.getTime() - i * 86_400_000);
    out.add(pragueDayKey(t));
  }
  return out;
}

/** Sheet / map label: "Replay biggest jam · 2 Dec 10:04". */
export function replayBiggestJamLabel(tDetect: string): string {
  return `Replay biggest jam · ${fmtDMon(tDetect)} ${fmtHm(tDetect)}`;
}

/** @deprecated use replayBiggestJamLabel — kept for any stray imports during revise. */
export function biggestJamLabel(tDetect: string): string {
  return replayBiggestJamLabel(tDetect);
}

/**
 * One bulb per jam open at `atMs`. No featured pulse — featured is the sheet CTA.
 */
export function buildReplayBulbs(
  jams: ReplayJamSource[],
  atMs: number,
): ReplayBulbMark[] {
  if (!Number.isFinite(atMs)) return [];
  const out: ReplayBulbMark[] = [];
  const seen = new Set<string>();
  for (const j of jams) {
    if (!j.edge || !j.jam_id) continue;
    if (seen.has(j.jam_id)) continue;
    if (!jamActiveAt(j, atMs)) continue;
    seen.add(j.jam_id);
    out.push({
      jam_id: j.jam_id,
      edge: j.edge,
      count: 1,
      t_detect: j.t_detect,
      t_start: j.t_start,
      featured: false,
      label: null,
      ...(typeof j.lat === 'number' && typeof j.lon === 'number'
        ? { lat: j.lat, lon: j.lon }
        : {}),
    });
  }
  return out;
}

/**
 * LIVE sheet copy when the detector reports no open jam.
 * Uses `/api/stats`.jams (whole recording ≈ last 10 days).
 */
export function noJamStatusLine(jamsLastDays: number | null | undefined): string {
  if (jamsLastDays == null || !Number.isFinite(jamsLastDays)) {
    return 'No tram jam right now';
  }
  const n = Math.max(0, Math.round(jamsLastDays));
  return `No tram jam right now · ${n} jams in the last 10 days`;
}
