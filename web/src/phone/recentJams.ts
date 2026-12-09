/**
 * LIVE empty-sheet "Recent jams" helpers.
 * Marks come from GET /api/history/index; stop labels prefer topology names.
 */

import {
  fmtDMon,
  fmtHm,
  humanStopLabel,
  isHiddenJam,
  parseTs,
} from './format';
import type { Topology } from './mapTypes';
import type { HistoryJamMark } from './types';

export type RecentJamRow = {
  jam_id: string;
  from_name: string;
  to_name: string;
  t_detect: string;
  n_queued: number;
  /** "8 Dec 22:06" Prague */
  whenLabel: string;
  /** "Depo Hostivař → Depo Hostivař" */
  title: string;
  /** "1 tram stuck" / "3 trams stuck" */
  stuckLabel: string;
};

function splitEdge(edge: string): [string, string] {
  const i = edge.indexOf('>');
  if (i < 0) return [edge, ''];
  return [edge.slice(0, i), edge.slice(i + 1)];
}

/** Prefer topology edge/stop names; never return stop codes. */
export function resolveJamStopNames(
  mark: Pick<HistoryJamMark, 'edge' | 'from_name' | 'to_name'>,
  topo: Topology | null,
): { from_name: string; to_name: string } {
  const edge = topo?.edges.find((e) => e.id === mark.edge);
  if (edge) {
    return {
      from_name: humanStopLabel(edge.from_name || mark.from_name, '…'),
      to_name: humanStopLabel(edge.to_name || mark.to_name, '…'),
    };
  }
  const [fromId, toId] = splitEdge(mark.edge);
  const fromStop = topo?.stops.find((s) => s.id === fromId);
  const toStop = topo?.stops.find((s) => s.id === toId);
  return {
    from_name: humanStopLabel(fromStop?.name || mark.from_name, '…'),
    to_name: humanStopLabel(toStop?.name || mark.to_name, '…'),
  };
}

export function formatJamWhen(tDetect: string): string {
  return `${fmtDMon(tDetect)} ${fmtHm(tDetect)}`;
}

export function formatStuckLabel(nQueued: number): string {
  const n = Math.max(0, Math.round(nQueued));
  return n === 1 ? '1 tram stuck' : `${n} trams stuck`;
}

/** Newest first by t_detect; at most `limit` rows. */
export function pickRecentJams(
  jams: readonly HistoryJamMark[],
  limit = 5,
  topo: Topology | null = null,
): RecentJamRow[] {
  const sorted = [...jams].sort(
    (a, b) => parseTs(b.t_detect).getTime() - parseTs(a.t_detect).getTime(),
  );
  const out: RecentJamRow[] = [];
  for (const j of sorted) {
    if (out.length >= Math.max(0, limit)) break;
    // Filter on raw mark names (not humanized "…") so stop-code fixtures stay.
    if (isHiddenJam(j)) continue;
    const names = resolveJamStopNames(j, topo);
    if (isHiddenJam(names)) continue;
    out.push({
      jam_id: j.jam_id,
      from_name: names.from_name,
      to_name: names.to_name,
      t_detect: j.t_detect,
      n_queued: j.n_queued,
      whenLabel: formatJamWhen(j.t_detect),
      title: `${names.from_name} → ${names.to_name}`,
      stuckLabel: formatStuckLabel(j.n_queued),
    });
  }
  return out;
}

/** CTA under Recent jams — real count from /api/stats.jams. */
export function seeAllRewinderLabel(jamCount: number | null | undefined): string {
  if (jamCount == null || !Number.isFinite(jamCount)) {
    return 'See all in the rewinder';
  }
  const n = Math.max(0, Math.round(jamCount));
  return `See all ${n} in the rewinder`;
}

/** Full-sheet / half-sheet status when rewind.index is still null. */
export function historyLoadStatus(opts: {
  indexReady: boolean;
  error: string | null;
  phoneHistoryReady: boolean;
}): string | null {
  if (opts.indexReady) return null;
  if (opts.error) return 'History unavailable';
  if (opts.phoneHistoryReady) return null;
  return 'History loading…';
}
