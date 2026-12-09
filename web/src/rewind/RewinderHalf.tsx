import { DayTrack } from './DayTrack';
import { HonestyLine } from './HonestyLine';
import { PlayControls } from './PlayControls';
import type { UseRewindResult } from './useRewind';
import { pragueDay } from './time';

export type RewinderHalfProps = {
  rewind: UseRewindResult;
  today: string;
  ready?: boolean;
};

/**
 * REPLAY Half sheet: Time of day track + Play only.
 * (Hero, Jams here since, card stay L9.) Sketch 6 order.
 */
export function RewinderHalf({ rewind, today, ready = true }: RewinderHalfProps) {
  const {
    anomalies,
    selectedDay,
    valueMs,
    playing,
    speed,
    honesty,
    seek,
    seekCommit,
    openJam,
    togglePlay,
    setSpeed,
  } = rewind;

  if (!ready) return null;

  const day = selectedDay ?? (valueMs > 0 ? pragueDay(valueMs) : today);

  return (
    <div className="fl-rewind">
      <DayTrack
        day={day}
        anomalies={anomalies}
        valueMs={valueMs}
        onSeek={seek}
        onDragEnd={seekCommit}
        onJamTap={openJam}
      />
      <PlayControls
        playing={playing}
        speed={speed}
        onTogglePlay={togglePlay}
        onSpeed={setSpeed}
      />
      <HonestyLine text={honesty} />
    </div>
  );
}
