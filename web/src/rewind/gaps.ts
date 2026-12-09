/** Gap helpers: never invent frames inside a gap; never bridge across one. */

import type { Gap, HonestyKind } from './types';
import { noRecordingGap, recordingStarts } from './honesty';
import { parseIsoMs } from './time';

export function findGapAt(ms: number, gaps: Gap[]): Gap | null {
  for (const g of gaps) {
    const from = parseIsoMs(g.from);
    const to = parseIsoMs(g.to);
    if (!Number.isFinite(from) || !Number.isFinite(to)) continue;
    // Inclusive start, exclusive end: inside the hole, no vehicles.
    if (ms >= from && ms < to) return g;
  }
  return null;
}

export function isBeforeFirst(ms: number, firstTs: string): boolean {
  const first = parseIsoMs(firstTs);
  return Number.isFinite(first) && ms < first;
}

export function isAtOrPastLiveEdge(ms: number, lastTs: string): boolean {
  const last = parseIsoMs(lastTs);
  return Number.isFinite(last) && ms >= last;
}

/**
 * Pick the honesty line for the current handle moment.
 * Prefer gap over before-first when both somehow apply.
 */
export function honestyForMoment(
  ms: number,
  firstTs: string,
  gaps: Gap[],
): { kind: HonestyKind; text: string | null; gap: Gap | null } {
  if (isBeforeFirst(ms, firstTs)) {
    return { kind: 'before_first', text: recordingStarts(firstTs), gap: null };
  }
  const gap = findGapAt(ms, gaps);
  if (gap) {
    return { kind: 'gap', text: noRecordingGap(gap), gap };
  }
  return { kind: null, text: null, gap: null };
}

/** True when a seek target sits inside a gap — skip for demo moments (kickoff 3.12). */
export function isInsideGap(ms: number, gaps: Gap[]): boolean {
  return findGapAt(ms, gaps) != null;
}

/** Next instant at or after `ms` that is outside every gap (or null if none before last). */
export function skipGapForward(ms: number, gaps: Gap[], lastTs: string): number | null {
  const last = parseIsoMs(lastTs);
  let t = ms;
  for (let i = 0; i < gaps.length + 2; i++) {
    if (Number.isFinite(last) && t >= last) return null;
    const g = findGapAt(t, gaps);
    if (!g) return t;
    t = parseIsoMs(g.to);
    if (!Number.isFinite(t)) return null;
  }
  return null;
}
