import type { AnomalyJam, Gap, HistoryIndex } from './types';
import { parseIsoMs, snapTo5Min } from './time';
import { TrackBar } from './TrackBar';

export type RecordingTrackProps = {
  index: HistoryIndex;
  valueMs: number;
  onSeek: (ms: number) => void;
  onJamTap: (jam: AnomalyJam) => void;
  onDragEnd?: (ms: number) => void;
};

/** Whole-recording track in 5-min bins (GET /api/history/index). Label: Day. */
export function RecordingTrack({
  index,
  valueMs,
  onSeek,
  onJamTap,
  onDragEnd,
}: RecordingTrackProps) {
  const start = parseIsoMs(index.t0);
  const end = start + index.n.length * index.step_s * 1000;
  const gaps: Gap[] = index.gaps;

  return (
    <TrackBar
      label="Day"
      rangeStartMs={start}
      rangeEndMs={end}
      valueMs={valueMs}
      gaps={gaps}
      jams={index.jams}
      snap={snapTo5Min}
      onSeek={onSeek}
      onJamTap={onJamTap}
      onDragEnd={onDragEnd}
    />
  );
}
