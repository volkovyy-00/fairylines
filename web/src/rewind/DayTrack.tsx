import type { AnomalyDay, AnomalyJam, Gap } from './types';
import { parseIsoMs, snapTo5Min } from './time';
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
