/** Prague-local time helpers for rewind marks (conventions.md Times). No event facts. */

const PRAGUE = 'Europe/Prague';

/**
 * Parse any ISO / manifest timestamp to epoch ms.
 * Also accepts epoch seconds or ms (anomaly `t_clear` may arrive as a number).
 */
export function parseIsoMs(iso: string | number): number {
  if (typeof iso === 'number') {
    if (!Number.isFinite(iso)) return NaN;
    return iso < 1e12 ? iso * 1000 : iso;
  }
  const trimmed = String(iso).trim();
  if (/^\d+(\.\d+)?$/.test(trimmed)) {
    const n = Number(trimmed);
    if (!Number.isFinite(n)) return NaN;
    return n < 1e12 ? n * 1000 : n;
  }
  const ms = Date.parse(trimmed);
  return Number.isFinite(ms) ? ms : NaN;
}

/** Parts of an instant in Prague wall time. */
export function pragueParts(ms: number): {
  year: number;
  month: number;
  day: number;
  hour: number;
  minute: number;
  second: number;
} {
  const fmt = new Intl.DateTimeFormat('en-GB', {
    timeZone: PRAGUE,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
  });
  const parts = Object.fromEntries(
    fmt.formatToParts(new Date(ms)).map((p) => [p.type, p.value]),
  ) as Record<string, string>;
  return {
    year: Number(parts.year),
    month: Number(parts.month),
    day: Number(parts.day),
    hour: Number(parts.hour),
    minute: Number(parts.minute),
    second: Number(parts.second),
  };
}

/** YYYY-MM-DD in Prague. */
export function pragueDay(ms: number): string {
  const p = pragueParts(ms);
  return `${p.year}-${String(p.month).padStart(2, '0')}-${String(p.day).padStart(2, '0')}`;
}

/** Compact mark YYYYMMDDTHHMM (5-min) or with SS. */
export function toCompactMark(ms: number, withSeconds = false): string {
  const p = pragueParts(ms);
  const base =
    `${p.year}${String(p.month).padStart(2, '0')}${String(p.day).padStart(2, '0')}` +
    `T${String(p.hour).padStart(2, '0')}${String(p.minute).padStart(2, '0')}`;
  if (!withSeconds) return base;
  return `${base}${String(p.second).padStart(2, '0')}`;
}

/**
 * Parse page-URL `t` (YYYYMMDDTHHMM or YYYYMMDDTHHMMSS) to epoch ms.
 * Seconds form is snapped down to the 10 s step (conventions.md rule 5).
 */
export function parseCompactT(t: string): number | null {
  const m = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})?$/.exec(t);
  if (!m) return null;
  const year = Number(m[1]);
  const month = Number(m[2]);
  const day = Number(m[3]);
  const hour = Number(m[4]);
  const minute = Number(m[5]);
  let second = m[6] != null ? Number(m[6]) : 0;
  second = Math.floor(second / 10) * 10;
  // Build as Prague local via Temporal-less offset: Dec is always +01:00.
  const iso = `${year}-${pad(month)}-${pad(day)}T${pad(hour)}:${pad(minute)}:${pad(second)}+01:00`;
  const ms = Date.parse(iso);
  return Number.isFinite(ms) ? ms : null;
}

/** Snap epoch ms down to a 5-minute Prague mark. */
export function snapTo5Min(ms: number): number {
  const p = pragueParts(ms);
  const minute = Math.floor(p.minute / 5) * 5;
  const iso = `${p.year}-${pad(p.month)}-${pad(p.day)}T${pad(p.hour)}:${pad(minute)}:00+01:00`;
  return Date.parse(iso);
}

/** Snap epoch ms up to a 5-minute Prague mark (at or after `ms`). */
export function ceilTo5Min(ms: number): number {
  const floored = snapTo5Min(ms);
  if (floored >= ms) return floored;
  return floored + 5 * 60 * 1000;
}

/**
 * Parse jam-door id suffix `@YYYYMMDDTHHMMSSZ` (UTC) to epoch ms.
 * Door may be null; returns null when missing / unparseable.
 */
export function parseDoorDetectMs(door: string | null | undefined): number | null {
  if (!door) return null;
  const at = door.lastIndexOf('@');
  if (at < 0) return null;
  const raw = door.slice(at + 1).trim();
  const m = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})?Z?$/i.exec(raw);
  if (!m) return null;
  const iso = `${m[1]}-${m[2]}-${m[3]}T${m[4]}:${m[5]}:${m[6] ?? '00'}Z`;
  const ms = Date.parse(iso);
  return Number.isFinite(ms) ? ms : null;
}

/** Snap epoch ms down to a 10 s Prague step. */
export function snapTo10s(ms: number): number {
  const p = pragueParts(ms);
  const second = Math.floor(p.second / 10) * 10;
  const iso = `${p.year}-${pad(p.month)}-${pad(p.day)}T${pad(p.hour)}:${pad(p.minute)}:${pad(second)}+01:00`;
  return Date.parse(iso);
}

/** HHMM of the 5-min chunk that holds `ms`. */
export function chunkHHMM(ms: number): string {
  const mark = snapTo5Min(ms);
  const p = pragueParts(mark);
  return `${pad(p.hour)}${pad(p.minute)}`;
}

/** Display hh:mm in Prague. */
export function formatHhMm(ms: number): string {
  const p = pragueParts(ms);
  return `${pad(p.hour)}:${pad(p.minute)}`;
}

/** Display `D Mon` (en) for badge {day}. */
export function formatDayLabel(ms: number): string {
  return new Intl.DateTimeFormat('en-GB', {
    timeZone: PRAGUE,
    day: 'numeric',
    month: 'short',
  }).format(new Date(ms));
}

/** first_ts display in Prague for honesty string. */
export function formatFirstTsPrague(iso: string): string {
  const ms = parseIsoMs(iso);
  if (!Number.isFinite(ms)) return iso;
  return new Intl.DateTimeFormat('en-GB', {
    timeZone: PRAGUE,
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  }).format(new Date(ms));
}

/** Day number under a door bulb (1..31). */
export function dayOfMonth(day: string): number {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(day);
  return m ? Number(m[3]) : 0;
}

function pad(n: number): string {
  return String(n).padStart(2, '0');
}
