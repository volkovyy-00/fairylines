/**
 * LIVE jam bulbs: last N days of history marks, aggregated by segment.
 * Size = how many times that edge jammed; click target = most recent jam
 * (featured jam wins on its edge). No event ids hardcoded.
 */

import { fmtDMon, fmtHm, pragueParts, parseTs } from './format';

export const BLOWN_WINDOW_DAYS = 10;

export type BlownSourceJam = {
  jam_id: string;
  edge: string;
  t_detect: string;
};

export type BlownMark = {
  jam_id: string;
  edge: string;
  count: number;
  t_detect: string;
  featured: boolean;
  label: string | null;
  lat?: number;
  lon?: number;
};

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

/** "Biggest jam · 2 Dec 10:04" from the jam's own detect time. */
export function biggestJamLabel(tDetect: string): string {
  return `Biggest jam · ${fmtDMon(tDetect)} ${fmtHm(tDetect)}`;
}

/**
 * One blown bulb per edge that jammed in the window.
 * Featured edge uses featuredJamId + label from featuredTDetect.
 */
export function buildBlownMarks(
  jams: BlownSourceJam[],
  opts: {
    now?: Date;
    windowDays?: number;
    featuredJamId?: string | null;
    featuredTDetect?: string | null;
    featuredLat?: number | null;
    featuredLon?: number | null;
  } = {},
): BlownMark[] {
  const now = opts.now ?? new Date();
  const windowDays = opts.windowDays ?? BLOWN_WINDOW_DAYS;
  const days = lastPragueDays(now, windowDays);
  const featuredId = opts.featuredJamId ?? null;
  const featuredT = opts.featuredTDetect ?? null;
  const featuredLat = opts.featuredLat ?? null;
  const featuredLon = opts.featuredLon ?? null;

  type Acc = { count: number; jam_id: string; t_detect: string; tMs: number };
  const byEdge = new Map<string, Acc>();

  for (const j of jams) {
    if (!j.edge || !j.jam_id) continue;
    if (!days.has(pragueDayKey(j.t_detect))) continue;
    const tMs = parseTs(j.t_detect).getTime();
    if (Number.isNaN(tMs)) continue;
    const prev = byEdge.get(j.edge);
    if (!prev) {
      byEdge.set(j.edge, {
        count: 1,
        jam_id: j.jam_id,
        t_detect: j.t_detect,
        tMs,
      });
      continue;
    }
    prev.count += 1;
    // Prefer the featured jam as the click target on its edge.
    if (featuredId && j.jam_id === featuredId) {
      prev.jam_id = j.jam_id;
      prev.t_detect = j.t_detect;
      prev.tMs = tMs;
    } else if (!featuredId || prev.jam_id !== featuredId) {
      if (tMs >= prev.tMs) {
        prev.jam_id = j.jam_id;
        prev.t_detect = j.t_detect;
        prev.tMs = tMs;
      }
    }
  }

  // Ensure featured appears even if its day fell outside a short fixture window.
  if (featuredId && featuredT) {
    const edge = featuredId.split('@')[0] ?? '';
    if (edge.includes('>')) {
      const prev = byEdge.get(edge);
      const tMs = parseTs(featuredT).getTime();
      if (!prev) {
        byEdge.set(edge, {
          count: 1,
          jam_id: featuredId,
          t_detect: featuredT,
          tMs,
        });
      } else {
        prev.jam_id = featuredId;
        prev.t_detect = featuredT;
        prev.tMs = tMs;
      }
    }
  }

  const marks: BlownMark[] = [];
  for (const [edge, acc] of byEdge) {
    const featured = featuredId != null && acc.jam_id === featuredId;
    marks.push({
      jam_id: acc.jam_id,
      edge,
      count: acc.count,
      t_detect: acc.t_detect,
      featured,
      label: featured && featuredT ? biggestJamLabel(featuredT) : null,
      ...(featured && featuredLat != null && featuredLon != null
        ? { lat: featuredLat, lon: featuredLon }
        : {}),
    });
  }
  return marks;
}
