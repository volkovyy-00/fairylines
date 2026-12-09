/**
 * Incident card titles and sentences — docs/design/DESIGN.md "Incident card"
 * and contracts/betterstack.md §12. Lead lines only from placeholders.md §6.
 */

import {
  feedInfoLine,
  fmtDetectLatency,
  fmtEventDate,
  fmtHm,
  fmtHms,
  leadOutcomeLine,
} from '../format';
import type { JamFile, LiveJam, Official } from '../types';

export interface CardView {
  label: string | null;
  title: string;
  titleFailed: boolean;
  sentence: string;
  openUrl: string | null;
  details: string[];
}

const REPLAYED_HONESTY =
  'Our detector would have fired at {t_detect}. No Better Stack incident existed then.';

function honesty(tDetect: string): string {
  return REPLAYED_HONESTY.replace('{t_detect}', fmtHm(tDetect));
}

function openSentence(file: JamFile): string {
  const official = file.official;
  const tDetect = fmtHm(file.t_detect);
  const latency = fmtDetectLatency(file.t_start, file.t_detect);
  if (!official) {
    return `We alerted Better Stack at ${tDetect}, ${latency} after the trams stopped.`;
  }
  switch (official.outcome) {
    case 'A':
      return `We alerted Better Stack at ${tDetect}. The alert appeared in the city's open feed ${official.lead_min ?? 0} min later.`;
    case 'B':
      return `We alerted Better Stack at ${tDetect}. The city's open feed already had it; we confirm it.`;
    default:
      return `We alerted Better Stack at ${tDetect}, ${latency} after the trams stopped.`;
  }
}

function leadDetails(official: Official | null): string[] {
  if (!official) return [];
  const lines: string[] = [leadOutcomeLine(official.outcome, official.lead_min)];
  if (official.outcome === 'A' || official.outcome === 'B' || official.outcome === 'R') {
    const info = feedInfoLine(official.first_seen, official.alert_start);
    if (info) lines.push(info);
  }
  return lines;
}

function metaLine(file: JamFile, nQueued: number): string {
  const lines = file.observed.at(-1)?.lines ?? [];
  return `${fmtHm(file.t_start)} · ${fmtHm(file.t_detect)} · ${nQueued} · ${lines.join(',')} · ${file.severity.level}`;
}

export function buildCard(
  file: JamFile,
  opts: {
    featuredJamId: string | null;
    ownerFile?: JamFile | null;
    ownerLive?: LiveJam | null;
    liveNQueued?: number;
  },
): CardView {
  const nQueued = opts.liveNQueued ?? file.observed.at(-1)?.n_queued ?? 0;
  const createMsg = file.messages.find((m) => m.type === 'create');

  // part_of: one line in place of own incident lines (betterstack.md §12)
  if (file.part_of) {
    return partOfCard(file, opts.ownerFile ?? null, opts.ownerLive ?? null, nQueued);
  }

  // Featured replay card check comes before the kind rule
  const isFeaturedReplay =
    opts.featuredJamId != null &&
    file.jam_id === opts.featuredJamId &&
    file.mode === 'replay';

  if (isFeaturedReplay) {
    const details: string[] = [];
    if (file.betterstack?.incident_id) {
      details.push('BETTER STACK INCIDENT');
      details.push(`#${file.betterstack.incident_id} · ${file.betterstack.status}`);
      details.push(`[REPLAY] CREATED ${file.betterstack.created_at}`);
    }
    details.push(...leadDetails(file.official));
    details.push(metaLine(file, nQueued));
    return {
      label: 'REPLAYED DETECTION',
      title: `Replayed jam · ${fmtEventDate(file.t_start)}`,
      titleFailed: false,
      sentence: `${honesty(file.t_detect)} This incident is a replay.`,
      openUrl: null,
      details,
    };
  }

  if (file.kind === 'replayed_detection' || (file.mode === 'replay' && file.kind !== 'betterstack')) {
    const details = [...leadDetails(file.official), metaLine(file, nQueued)];
    if (createMsg) details.push(`Would have been sent ${fmtHms(createMsg.ts)}`);
    return {
      label: 'REPLAYED DETECTION',
      title: 'No alert was sent',
      titleFailed: false,
      sentence: honesty(file.t_detect),
      openUrl: null,
      details,
    };
  }

  if (file.kind === 'dry_run') {
    const details: string[] = ['DRY RUN, not sent'];
    if (createMsg) details.push(createMsg.title);
    details.push(...leadDetails(file.official));
    if (createMsg) details.push(`Would have been sent ${fmtHms(createMsg.ts)}`);
    details.push(metaLine(file, nQueued));
    return {
      label: 'DRY RUN',
      title: 'Nothing was sent',
      titleFailed: false,
      sentence: `This is a dry run. We would have alerted Better Stack at ${fmtHm(file.t_detect)}.`,
      openUrl: null,
      details,
    };
  }

  if (file.kind === 'failed') {
    const details: string[] = [];
    const code = file.betterstack?.http;
    details.push(`Better Stack call failed: HTTP ${code ?? '?'}`);
    if (file.betterstack?.error) details.push(file.betterstack.error);
    details.push(...leadDetails(file.official));
    details.push(metaLine(file, nQueued));
    return {
      label: null,
      title: 'Alert not delivered',
      titleFailed: true,
      sentence: 'We could not reach Better Stack. The jam is still tracked here.',
      openUrl: null,
      details,
    };
  }

  // kind null (pending/suppressed) → no Better Stack card chrome beyond jam cleared / open
  if (file.t_clear != null) {
    const resolved = file.betterstack?.resolved_at != null;
    let sentence = `Trams moved again at ${fmtHm(file.t_clear)}.`;
    if (resolved) sentence += ' Better Stack closed the incident.';
    const details: string[] = [];
    if (file.kind === 'betterstack' && file.betterstack?.incident_id) {
      details.push('BETTER STACK INCIDENT');
      details.push(`#${file.betterstack.incident_id} · ${file.betterstack.status}`);
      details.push(`CREATED ${file.betterstack.created_at}`);
    }
    details.push(...leadDetails(file.official));
    details.push(metaLine(file, nQueued));
    if (createMsg?.sent) details.push(`Sent ${fmtHms(createMsg.ts)}`);
    const openUrl =
      file.mode === 'live' && file.betterstack?.url ? file.betterstack.url : null;
    return {
      label: null,
      title: 'Jam cleared',
      titleFailed: false,
      sentence,
      openUrl,
      details,
    };
  }

  if (file.kind === null) {
    // No Better Stack card (pending/suppressed) — still show open jam sentence lightly
    return {
      label: null,
      title: 'Alert sent',
      titleFailed: false,
      sentence: openSentence(file),
      openUrl: null,
      details: [...leadDetails(file.official), metaLine(file, nQueued)],
    };
  }

  // kind: betterstack, open
  const details: string[] = [];
  if (file.betterstack?.incident_id) {
    details.push('BETTER STACK INCIDENT');
    details.push(`#${file.betterstack.incident_id} · ${file.betterstack.status}`);
    details.push(`CREATED ${file.betterstack.created_at}`);
  }
  details.push(...leadDetails(file.official));
  details.push(metaLine(file, nQueued));
  if (createMsg?.sent) details.push(`Sent ${fmtHms(createMsg.ts)}`);
  const openUrl =
    file.mode === 'live' && file.betterstack?.url ? file.betterstack.url : null;
  return {
    label: null,
    title: 'Alert sent',
    titleFailed: false,
    sentence: openSentence(file),
    openUrl,
    details,
  };
}

function partOfCard(
  file: JamFile,
  ownerFile: JamFile | null,
  ownerLive: LiveJam | null,
  nQueued: number,
): CardView {
  const ownerFrom = ownerFile?.from_name ?? ownerLive?.from_name ?? '…';
  const ownerTo = ownerFile?.to_name ?? ownerLive?.to_name ?? '…';
  const ownerKind = ownerFile?.kind ?? null;
  const ownerId =
    ownerFile?.betterstack?.incident_id ?? ownerLive?.incident_id ?? null;

  let sentence = `This queue belongs to the ${ownerFrom} → ${ownerTo} jam. One alert covers both.`;
  if (ownerKind === 'dry_run') {
    sentence = `This queue belongs to the ${ownerFrom} → ${ownerTo} jam. That alert was a dry run, so nothing was sent.`;
  } else if (ownerKind === 'failed') {
    sentence = `This queue belongs to the ${ownerFrom} → ${ownerTo} jam. That alert could not be delivered.`;
  }

  const details: string[] = [];
  if (ownerId) {
    details.push(`part of #${ownerId}`);
  } else if (ownerKind === 'dry_run') {
    details.push(`part of ${ownerFrom} → ${ownerTo}`);
    details.push('DRY RUN, not sent');
  } else if (ownerKind === 'failed') {
    details.push(`part of ${ownerFrom} → ${ownerTo}`);
    details.push(
      `Better Stack call failed: HTTP ${ownerFile?.betterstack?.http ?? '?'}`,
    );
  } else {
    details.push(`part of ${ownerFrom} → ${ownerTo}`);
  }
  details.push(...leadDetails(file.official));
  details.push(metaLine(file, nQueued));

  return {
    label: null,
    title: 'Part of a bigger jam',
    titleFailed: false,
    sentence,
    openUrl: null,
    details,
  };
}
