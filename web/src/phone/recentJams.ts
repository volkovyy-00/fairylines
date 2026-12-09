/**
 * LIVE empty-sheet "Recent jams" helpers.
 * Marks come from GET /api/history/index; stop labels prefer topology names.
 */

import { fmtDMon, fmtHm, parseTs } from './format';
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

function looksLikeStopCode(name: string): boolean {
  return /^U\d+Z\d+P$/i.test(name.trim());
}

function splitEdge(edge: string): [string, string] {
  const i = edge.indexOf('>');
  if (i < 0) return [edge, ''];
  return [edge.slice(0, i), edge.slice(i + 1)];
}

/** Prefer topology edge/stop names over raw stop codes on history marks. */
export function resolveJamStopNames(
  mark: Pick<HistoryJamMark, 'edge' | 'from_name' | 'to_name'>,
  topo: Topology | null,
): { from_name: string; to_name: string } {
  const edge = topo?.edges.find((e) => e.id === mark.edge);
  if (edge) {
    const from =
      (edge.from_name && edge.from_name.trim()) ||
      edge.from ||
      mark.from_name;
    const to =
      (edge.to_name && edge.to_name.trim()) || edge.to || mark.to_name;
    return { from_name: from, to_name: to };
  }
  const [fromId, toId] = splitEdge(mark.edge);
  const fromStop = topo?.stops.find((s) => s.id === fromId);
  const toStop = topo?.stops.find((s) => s.id === toId);
  const from =
    (fromStop?.name && fromStop.name.trim()) ||
    (!looksLikeStopCode(mark.from_name) ? mark.from_name : fromId) ||
    mark.from_name;
  const to =
    (toStop?.name && toStop.name.trim()) ||
    (!looksLikeStopCode(mark.to_name) ? mark.to_name : toId) ||
    mark.to_name;
  return { from_name: from, to_name: to };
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
  return sorted.slice(0, Math.max(0, limit)).map((j) => {
    const names = resolveJamStopNames(j, topo);
    return {
      jam_id: j.jam_id,
      from_name: names.from_name,
      to_name: names.to_name,
      t_detect: j.t_detect,
      n_queued: j.n_queued,
      whenLabel: formatJamWhen(j.t_detect),
      title: `${names.from_name} → ${names.to_name}`,
      stuckLabel: formatStuckLabel(j.n_queued),
    };
  });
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
