import { DayPicker } from './DayPicker';
import { DayTrack } from './DayTrack';
import { HonestyLine } from './HonestyLine';
import { PlayControls } from './PlayControls';
import { RecordingTrack } from './RecordingTrack';
import type { UseRewindResult } from './useRewind';
import { pragueDay } from './time';

export type RewinderFullProps = {
  rewind: UseRewindResult;
  /** Prague YYYY-MM-DD for today's emerald bulb. */
  today: string;
  /** When false (stats first_ts null), show no track (7.9). */
  ready?: boolean;
};

/**
 * Full-sheet rewinder: door bulbs, whole-recording track, day track, play.
 * Sketch 5. L9 mounts this in the Full sheet.
 */
export function RewinderFull({ rewind, today, ready = true }: RewinderFullProps) {
  const {
    index,
    anomalies,
    selectedDay,
    valueMs,
    playing,
    speed,
    honesty,
    error,
    selectDay,
    seek,
    seekCommit,
    openJam,
    togglePlay,
    setSpeed,
  } = rewind;

  if (!ready || index == null) {
    return (
      <div className="fl-rewind">
        {error ? <div className="fl-rewind__honesty">{error}</div> : null}
      </div>
    );
  }

  const day = selectedDay ?? pragueDay(valueMs) ?? today;

  return (
    <div className="fl-rewind">
      <DayPicker
        days={index.days}
        selectedDay={selectedDay}
        today={today}
        onSelectDay={(d) => selectDay(d.day)}
      />
      <RecordingTrack
        index={index}
        valueMs={valueMs}
        onSeek={seek}
        onDragEnd={seekCommit}
        onJamTap={openJam}
      />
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
