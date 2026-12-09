/** Exact honesty strings from contracts/placeholders.md section 7. */

import type { Gap } from './types';
import { formatFirstTsPrague, formatHhMm, parseIsoMs } from './time';

export const REPLAYED_DETECTION = 'REPLAYED DETECTION';

export function replayedDetectionLine(tDetectIso: string): string {
  return `Our detector would have fired at ${tDetectIso}. No Better Stack incident existed then.`;
}

/**
 * Plain forecast asof line — no leading MODELLED (chip lives once on the sheet).
 * Compact marks / ISO both format as "Forecast made at HH:MM, D Mon".
 */
export function modelledForecastChip(asof: string): string {
  const compact = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})/.exec(asof);
  if (compact) {
    const months = [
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
    const mo = Number(compact[2]) - 1;
    const day = `${Number(compact[3])} ${months[mo] ?? compact[2]}`;
    return `Forecast made at ${compact[4]}:${compact[5]}, ${day}`;
  }
  const d = new Date(asof);
  if (Number.isNaN(d.getTime())) return `Forecast made at ${asof}`;
  // Prague = UTC+1 in December
  const t = new Date(d.getTime() + 3600_000);
  const months = [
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
  const pad = (n: number) => (n < 10 ? `0${n}` : String(n));
  return `Forecast made at ${pad(t.getUTCHours())}:${pad(t.getUTCMinutes())}, ${t.getUTCDate()} ${months[t.getUTCMonth()]}`;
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
