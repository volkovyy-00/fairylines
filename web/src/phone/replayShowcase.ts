/**
 * REPLAY jam showcase helpers: demo start from featured detect, open toasts,
 * newly-opened / newly-cleared jam detection for flash + fade.
 * No jam ids typed here — callers pass stats/history values.
 */

import { jamActiveAt, jamTimeMs } from './blownMarks';
import { fmtDMon } from './format';
import type { MapJam } from './mapTypes';
import { pickObservedMinute } from './observedAt';
import { resolveJamStopNames } from './recentJams';
import type { Topology } from './mapTypes';
import type { HistoryJamMark, JamFile } from './types';

/** Wall-clock lead before the featured jam so the open is visible in playback. */
export const DEMO_LEAD_MS = 14 * 60_000;
/** Flash featured pulse after a jam opens. */
export const JAM_FLASH_MS = 900;
/** Keep clearing jams briefly so the map can fade them out. */
export const JAM_FADE_MS = 700;

export type ShowcaseJam = Pick<
  HistoryJamMark,
  'jam_id' | 'edge' | 'from_name' | 'to_name' | 't_start' | 't_detect' | 't_clear' | 'n_queued'
> & {
  lat?: number;
  lon?: number;
  severity?: HistoryJamMark['severity'];
};

/** Epoch ms for Demo start: featured t_start/t_detect minus lead, snapped to 5 min. */
export function demoReplayStartMs(featuredStartMs: number, leadMs = DEMO_LEAD_MS): number {
  if (!Number.isFinite(featuredStartMs)) return NaN;
  const raw = featuredStartMs - leadMs;
  // Snap down to Prague-aligned 5-minute wall step via epoch math (UTC+1 Dec).
  const step = 5 * 60_000;
  return Math.floor(raw / step) * step;
}

/**
 * LIVE sheet CTA for the featured-jam lead-in.
 * Date comes from the demo start instant (derived at runtime — no typed event facts).
 */
export function demoReplayLabel(startMs: number): string {
  if (!Number.isFinite(startMs)) return 'Watch the jam build up';
  // Label the jam's day; startMs is detect−lead so add the lead back for the day stamp.
  const jamDay = new Date(startMs + DEMO_LEAD_MS);
  return `Watch the ${fmtDMon(jamDay)} jam build up`;
}

/** Toast copy: "Jam opened · A → B · n trams" with human stop names. */
export function jamOpenedToast(
  jam: Pick<ShowcaseJam, 'edge' | 'from_name' | 'to_name' | 'n_queued'>,
  topo: Topology | null,
): string {
  const names = resolveJamStopNames(jam, topo);
  const n = Math.max(0, Math.round(jam.n_queued));
  const tramWord = n === 1 ? 'tram' : 'trams';
  return `Jam opened · ${names.from_name} → ${names.to_name} · ${n} ${tramWord}`;
}

/** Jam ids newly active at `atMs` that were inactive at `prevMs`. */
export function newlyOpenedJamIds(
  jams: ShowcaseJam[],
  prevMs: number,
  atMs: number,
): string[] {
  if (!Number.isFinite(atMs)) return [];
  const out: string[] = [];
  for (const j of jams) {
    if (!jamActiveAt(j, atMs)) continue;
    // First sample in REPLAY: treat as open only if start is at/near the handle
    // so seeking into an already-open jam does not toast.
    if (!Number.isFinite(prevMs) || prevMs <= 0) {
      const start = jamTimeMs(j.t_start);
      if (Number.isFinite(start) && atMs - start < 15_000) out.push(j.jam_id);
      continue;
    }
    if (!jamActiveAt(j, prevMs)) out.push(j.jam_id);
  }
  return out;
}

/** Jam ids that were active at prev and cleared by atMs. */
export function newlyClearedJamIds(
  jams: ShowcaseJam[],
  prevMs: number,
  atMs: number,
): string[] {
  if (!Number.isFinite(prevMs) || !Number.isFinite(atMs) || prevMs <= 0) return [];
  const out: string[] = [];
  for (const j of jams) {
    if (jamActiveAt(j, prevMs) && !jamActiveAt(j, atMs)) out.push(j.jam_id);
  }
  return out;
}

/** Build MapJam list for REPLAY open jams; member_ids from jam-file observed at handle. */
export function replayJamsToMapJams(
  active: ShowcaseJam[],
  allKnown: ShowcaseJam[],
  filesById: Map<string, JamFile>,
  handleMs: number,
  fadingIds: ReadonlySet<string> = new Set(),
): MapJam[] {
  const out: MapJam[] = [];
  const seen = new Set<string>();
  const byId = new Map(allKnown.map((j) => [j.jam_id, j]));

  const pushOne = (j: ShowcaseJam, state: MapJam['state']) => {
    if (seen.has(j.jam_id)) return;
    seen.add(j.jam_id);
    const file = filesById.get(j.jam_id);
    const obs = file ? pickObservedMinute(file.observed, handleMs) : null;
    out.push({
      jam_id: j.jam_id,
      edge: file?.jam_key ?? j.edge,
      severity: j.severity ?? file?.severity.level ?? 'minor',
      lat: file?.lat ?? j.lat ?? 0,
      lon: file?.lon ?? j.lon ?? 0,
      area_name: file?.area?.name ?? file?.from_name ?? j.from_name,
      member_ids: state === 'clearing' ? [] : (obs?.vehicles ?? []),
      state,
    });
  };

  for (const j of active) pushOne(j, 'open');
  for (const id of fadingIds) {
    if (seen.has(id)) continue;
    const known = byId.get(id);
    if (known) {
      pushOne(known, 'clearing');
      continue;
    }
    const file = filesById.get(id);
    if (!file) continue;
    seen.add(id);
    out.push({
      jam_id: id,
      edge: file.jam_key,
      severity: file.severity.level,
      lat: file.lat,
      lon: file.lon,
      area_name: file.area?.name ?? file.from_name,
      member_ids: [],
      state: 'clearing',
    });
  }
  return out;
}
