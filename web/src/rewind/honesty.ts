/** Exact honesty strings from contracts/placeholders.md section 7. */

import type { Gap } from './types';
import { formatFirstTsPrague, formatHhMm, parseIsoMs } from './time';

export const REPLAYED_DETECTION = 'REPLAYED DETECTION';

export function replayedDetectionLine(tDetectIso: string): string {
  return `Our detector would have fired at ${tDetectIso}. No Better Stack incident existed then.`;
}

export function modelledForecastChip(asof: string): string {
  return `MODELLED · forecast as computed at ${asof}`;
}

/** "No recording {hh:mm}-{hh:mm} (recorder offline)" */
export function noRecordingGap(gap: Gap): string {
  const fromMs = parseIsoMs(gap.from);
  const toMs = parseIsoMs(gap.to);
  return `No recording ${formatHhMm(fromMs)}-${formatHhMm(toMs)} (recorder offline)`;
}

/** "Recording starts {first_ts}. Nothing earlier exists." */
export function recordingStarts(firstTs: string): string {
  return `Recording starts ${formatFirstTsPrague(firstTs)}. Nothing earlier exists.`;
}
