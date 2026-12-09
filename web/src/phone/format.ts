/** Display helpers. Prague = UTC+1 in December (conventions.md). No event facts typed here. */

const PRAGUE_OFFSET_MS = 60 * 60 * 1000;
const MONTHS = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
] as const;

export function parseTs(iso: string): Date {
  return new Date(iso);
}

export function pragueParts(d: Date): {
  y: number;
  mo: number;
  day: number;
  h: number;
  mi: number;
  s: number;
} {
  const t = new Date(d.getTime() + PRAGUE_OFFSET_MS);
  return {
    y: t.getUTCFullYear(),
    mo: t.getUTCMonth(),
    day: t.getUTCDate(),
    h: t.getUTCHours(),
    mi: t.getUTCMinutes(),
    s: t.getUTCSeconds(),
  };
}

function pad2(n: number): string {
  return n < 10 ? `0${n}` : String(n);
}

/** HH:MM Prague */
export function fmtHm(isoOrDate: string | Date): string {
  const d = typeof isoOrDate === 'string' ? parseTs(isoOrDate) : isoOrDate;
  const p = pragueParts(d);
  return `${pad2(p.h)}:${pad2(p.mi)}`;
}

/** HH:MM:SS Prague */
export function fmtHms(isoOrDate: string | Date): string {
  const d = typeof isoOrDate === 'string' ? parseTs(isoOrDate) : isoOrDate;
  const p = pragueParts(d);
  return `${pad2(p.h)}:${pad2(p.mi)}:${pad2(p.s)}`;
}

/** D Mon Prague, e.g. 30 Nov */
export function fmtDMon(isoOrDate: string | Date): string {
  const d = typeof isoOrDate === 'string' ? parseTs(isoOrDate) : isoOrDate;
  const p = pragueParts(d);
  return `${p.day} ${MONTHS[p.mo]}`;
}

/** Written event date for "Replayed jam · {event_date}" — Prague calendar of t_start. */
export function fmtEventDate(iso: string): string {
  return fmtDMon(iso);
}

/** alert_start is epoch seconds UTC → HH:MM Prague */
export function fmtAlertStart(epochS: number): string {
  return fmtHm(new Date(epochS * 1000));
}

/** {detect_latency}: t_detect - t_start → "4 min 40 s" / "40 s" / "2 min" */
export function fmtDetectLatency(tStart: string, tDetect: string): string {
  const s = Math.max(0, Math.round((parseTs(tDetect).getTime() - parseTs(tStart).getTime()) / 1000));
  if (s < 60) return `${s} s`;
  const min = Math.floor(s / 60);
  const rem = s % 60;
  if (rem === 0) return `${min} min`;
  return `${min} min ${rem} s`;
}

/** Whole minutes from a to b (not capped). */
export function blockedMin(fromIso: string, toIso: string): number {
  return Math.max(0, Math.floor((parseTs(toIso).getTime() - parseTs(fromIso).getTime()) / 60_000));
}

/** queue_m: metres below 1000, else "1.2 km" */
export function fmtQueueM(m: number): string {
  if (m < 1000) return `${Math.round(m)} m`;
  return `${(m / 1000).toFixed(1)} km`;
}

/** Whole counts with grouping: 68915 → "68,915". */
export function fmtCount(n: number): string {
  return Math.round(n).toLocaleString('en-US');
}

/**
 * Large counters for the About/counters row.
 * ≥1M → one-decimal millions ("36.7M"); else grouped digits.
 */
export function fmtCompactCount(n: number): string {
  const abs = Math.abs(n);
  if (abs >= 1_000_000) {
    const m = n / 1_000_000;
    const body = Math.abs(m) >= 100 ? Math.round(m).toString() : m.toFixed(1).replace(/\.0$/, '');
    return `${body}M`;
  }
  return fmtCount(n);
}

/** Lead outcome on-screen strings — placeholders.md §6 only. */
export function leadOutcomeLine(
  outcome: 'A' | 'B' | 'R' | 'C' | 'D',
  leadMin: number | null,
): string {
  switch (outcome) {
    case 'A':
      return `OPEN FEED: ${leadMin ?? 0} MIN LATER`;
    case 'B':
      return 'OPEN FEED HAD IT · WE CONFIRM';
    case 'R':
      return 'OPEN FEED: RELATED ALERT';
    case 'C':
      return 'OPEN FEED: NO ALERT AT ALL';
    case 'D':
      return 'OPEN FEED: NOT MEASURABLE';
  }
}

export function feedInfoLine(
  firstSeen: string | null,
  alertStart: number | null,
): string | null {
  if (!firstSeen) return null;
  const feed = `FEED ${fmtHms(firstSeen)}`;
  if (alertStart == null) return feed;
  return `${feed} · ALERT START ${fmtAlertStart(alertStart)}`;
}

/** Strip leading L from lake route_id → short line label. */
export function shortLine(routeId: string): string {
  return routeId.startsWith('L') ? routeId.slice(1) : routeId;
}

/** True for Golemio-style stop / area codes (never show these in UI). */
export function looksLikeStopCode(name: string): boolean {
  const s = name.trim().replace(/^area:/i, '');
  return /^U\d+(Z\d+P)?$/i.test(s);
}

/** Human stop label — never returns a stop id. */
export function humanStopLabel(
  raw: string | null | undefined,
  fallback = 'This stop',
): string {
  if (raw == null) return fallback;
  const t = raw.trim();
  if (!t || looksLikeStopCode(t)) return fallback;
  return t;
}

/** Human A → B for jam / consent titles. */
export function humanEdgeLabel(
  from: string | null | undefined,
  to: string | null | undefined,
  fallback = 'This track',
): string {
  const a = humanStopLabel(from, '…');
  const b = humanStopLabel(to, '…');
  if (a === '…' && b === '…') return fallback;
  if (b === '…') return a === '…' ? fallback : a;
  if (a === '…') return b;
  return `${a} → ${b}`;
}

/** True for depot / garage stop names (Czech "Depo …"). */
export function isDepotStopName(name: string | null | undefined): boolean {
  if (name == null) return false;
  return /^depo\b/i.test(name.trim());
}

/**
 * Hide self-loop and depot jams from sheets/map
 * (e.g. "Depo Hostivař → Depo Hostivař").
 * Stop codes / missing names are not treated as self-loops.
 */
export function isHiddenJam(j: {
  from_name?: string | null;
  to_name?: string | null;
}): boolean {
  const from = (j.from_name ?? '').trim();
  const to = (j.to_name ?? '').trim();
  if (isDepotStopName(from) || isDepotStopName(to)) return true;
  if (!from || !to) return false;
  // Unresolved placeholders / stop codes are not real self-loops.
  if (from === '…' || to === '…') return false;
  if (looksLikeStopCode(from) || looksLikeStopCode(to)) return false;
  return from === to;
}

/** Forecast honesty without a second MODELLED chip or raw ISO. */
export function forecastMadeAtLabel(asof: string): string {
  const fromMark = fmtReplayMark(asof);
  if (fromMark) return `Forecast made at ${fromMark.hm}, ${fromMark.day}`;
  return `Forecast made at ${fmtHm(asof)}, ${fmtDMon(asof)}`;
}

/** Encode jam_id for path/query: > → %3E, @ → %40 */
export function encodeJamId(jamId: string): string {
  return jamId.replace(/>/g, '%3E').replace(/@/g, '%40');
}

/** Encode closure target (edge or area:…) for path. */
export function encodeTarget(target: string): string {
  return target.replace(/>/g, '%3E');
}

/** Compact mark YYYYMMDDTHHMM Prague from Date. */
export function toCompactMark(d: Date): string {
  const p = pragueParts(d);
  return `${p.y}${pad2(p.mo + 1)}${pad2(p.day)}T${pad2(p.h)}${pad2(p.mi)}`;
}

/**
 * Label parts from a compact URL `t` or an ISO timestamp.
 * Compact marks are Prague wall time already — never reinterpret as UTC "today".
 */
export function fmtReplayMark(
  markOrIso: string,
): { day: string; hm: string } | null {
  const compact = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})?$/.exec(markOrIso);
  if (compact) {
    const mo = Number(compact[2]) - 1;
    if (mo < 0 || mo > 11) return null;
    return {
      day: `${Number(compact[3])} ${MONTHS[mo]}`,
      hm: `${compact[4]}:${compact[5]}`,
    };
  }
  if (!markOrIso.includes('T') || markOrIso.length < 10) return null;
  const d = parseTs(markOrIso);
  if (Number.isNaN(d.getTime())) return null;
  return { day: fmtDMon(d), hm: fmtHm(d) };
}

/**
 * Live detector open set (contracts/design/map-api.ts MapJam.state).
 * INCIDENT / GROWING / CLEARING draw on the LIVE map; CLEARED never does.
 */
export function isOpenJam(state: string): boolean {
  return (
    state === 'INCIDENT' || state === 'GROWING' || state === 'CLEARING'
  );
}

export function haversineM(a: { lat: number; lon: number }, b: { lat: number; lon: number }): number {
  const R = 6371000;
  const toR = (x: number) => (x * Math.PI) / 180;
  const dLat = toR(b.lat - a.lat);
  const dLon = toR(b.lon - a.lon);
  const lat1 = toR(a.lat);
  const lat2 = toR(b.lat);
  const h =
    Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}
