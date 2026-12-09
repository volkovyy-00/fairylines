import { isInsideGap, skipGapForward } from './gaps';
import type { AnomalyDay, AnomalyJam, Gap, HistoryIndex } from './types';
import {
  ceilTo5Min,
  parseDoorDetectMs,
  parseIsoMs,
  snapTo5Min,
} from './time';
import { TrackBar } from './TrackBar';

export type DayTrackProps = {
  day: string;
  /** Anomalies for the day (jams + gaps). */
  anomalies: AnomalyDay | null;
  valueMs: number;
  onSeek: (ms: number) => void;
  onJamTap: (jam: AnomalyJam) => void;
  onDragEnd?: (ms: number) => void;
};

/** One-day track in 5-min steps. Label: Time of day. */
export function DayTrack({
  day,
  anomalies,
  valueMs,
  onSeek,
  onJamTap,
  onDragEnd,
}: DayTrackProps) {
  // Prague day window 00:00–24:00 (+01:00 in December).
  const start = Date.parse(`${day}T00:00:00+01:00`);
  const end = Date.parse(`${day}T24:00:00+01:00`);
  const gaps: Gap[] = anomalies?.gaps ?? [];
  const jams: AnomalyJam[] = anomalies?.jams ?? [];

  // Keep value inside the day when anomalies load late.
  const clamped =
    Number.isFinite(start) && Number.isFinite(end)
      ? Math.max(start, Math.min(end - 1, valueMs))
      : valueMs;

  return (
    <TrackBar
      label="Time of day"
      rangeStartMs={start}
      rangeEndMs={end}
      valueMs={clamped}
      gaps={gaps}
      jams={jams}
      snap={(ms) => {
        const s = snapTo5Min(ms);
        if (!Number.isFinite(start)) return s;
        return Math.max(start, Math.min(end - 5 * 60 * 1000, s));
      }}
      onSeek={onSeek}
      onJamTap={onJamTap}
      onDragEnd={onDragEnd}
    />
  );
}

/** Helper: start of a Prague day as epoch ms. */
export function dayStartMs(day: string): number {
  return parseIsoMs(`${day}T00:00:00+01:00`);
}

/**
 * Where a day-bulb tap should land: inside the recorded range for that day.
 * Never returns a time before first_ts (floor snap would bounce LIVE).
 * Prefers the day's door detect time when present.
 */
export function dayLandingMs(
  day: string,
  index: Pick<HistoryIndex, 'first_ts' | 'last_ts' | 'gaps' | 'days'>,
): number | null {
  const first = parseIsoMs(index.first_ts);
  const last = parseIsoMs(index.last_ts);
  if (!Number.isFinite(first) || !Number.isFinite(last) || last <= first) {
    return null;
  }

  const start = dayStartMs(day);
  const dayMeta = index.days.find((d) => d.day === day);
  const doorMs = parseDoorDetectMs(dayMeta?.door ?? null);

  let ms = doorMs != null && Number.isFinite(doorMs) ? doorMs : start;
  if (ms < first) ms = first;
  if (ms >= last) ms = Math.max(first, last - 10_000);

  if (isInsideGap(ms, index.gaps)) {
    const skipped = skipGapForward(ms, index.gaps, index.last_ts);
    if (skipped == null) return null;
    ms = skipped;
  }

  // URL compact mark uses 5-min bins; never write a mark before first_ts.
  let mark = snapTo5Min(ms);
  if (mark < first) mark = ceilTo5Min(first);
  if (mark >= last) mark = snapTo5Min(last - 1);
  if (mark < first || mark >= last) return null;
  return mark;
}
