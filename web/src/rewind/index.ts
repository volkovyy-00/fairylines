/**
 * L10 History rewinder (contracts/components.md 7.12).
 * L9 mounts these into App phone/hud slots; both use L1 clock.ts.
 */

import './rewind.css';

export type {
  AnomalyDay,
  AnomalyJam,
  Chunk,
  Gap,
  HistoryDay,
  HistoryIndex,
  HonestyKind,
  IncidentFile,
  ReplaySpeed,
  ReplayVehicle,
} from './types';

export {
  encodeJamId,
  fetchAnomalies,
  fetchChunk,
  fetchChunkCached,
  fetchHistoryIndex,
  fetchIncident,
  clearChunkCache,
  RewindFetchError,
} from './fetch';

export {
  chunkKeyFor,
  decodeChunkAllSteps,
  decodeChunkAt,
  nextStepMs,
  PREFETCH_AHEAD_MS,
  prefetchKeys,
  stepIndexAt,
} from './chunk';

export {
  JUMP_DIST_M,
  JUMP_GAP_MS,
  haversineM,
  ingestStepFixes,
  prevFixIndex,
  sampleAllAt,
  sampleVehicleAt,
} from './motion';
export type { MotionFix } from './motion';

export {
  findGapAt,
  honestyForMoment,
  isAtOrPastLiveEdge,
  isBeforeFirst,
  isInsideGap,
  skipGapForward,
} from './gaps';

export {
  modelledForecastChip,
  noRecordingGap,
  recordingStarts,
  REPLAYED_DETECTION,
  replayedDetectionLine,
} from './honesty';

export {
  chunkHHMM,
  dayOfMonth,
  formatDayLabel,
  formatFirstTsPrague,
  formatHhMm,
  parseCompactT,
  parseIsoMs,
  pragueDay,
  pragueParts,
  ceilTo5Min,
  parseDoorDetectMs,
  snapTo10s,
  snapTo5Min,
  toCompactMark,
} from './time';

export { RewindPlayer } from './player';
export type { PlayerFrame, PlayerOpts } from './player';

export { asReplaySpeed, pageClock } from './clock';
export type { ClockApi, ClockState } from './clock';

export type { RewindMapApi, RewindMapVehicle } from './map-bridge';

export { DayPicker } from './DayPicker';
export type { DayPickerProps } from './DayPicker';

export { TrackBar } from './TrackBar';
export type { TrackBarProps } from './TrackBar';

export { RecordingTrack } from './RecordingTrack';
export type { RecordingTrackProps } from './RecordingTrack';

export { DayTrack, dayLandingMs, dayStartMs } from './DayTrack';
export type { DayTrackProps } from './DayTrack';

export { PlayControls } from './PlayControls';
export type { PlayControlsProps } from './PlayControls';

export { HonestyLine } from './HonestyLine';
export type { HonestyLineProps } from './HonestyLine';

export { ReplayBadge } from './ReplayBadge';
export type { ReplayBadgeProps } from './ReplayBadge';

export { RewinderFull } from './RewinderFull';
export type { RewinderFullProps } from './RewinderFull';

export { RewinderHalf } from './RewinderHalf';
export type { RewinderHalfProps } from './RewinderHalf';

export { useRewind } from './useRewind';
export type { UseRewindArgs, UseRewindResult } from './useRewind';
