/**
 * Pending track selection before WHAT-IF (owner override: consent before block).
 */

import { humanEdgeLabel, humanStopLabel } from './format';
import type { Topology } from './mapTypes';

export type PendingBlock =
  | { kind: 'edge'; key: string }
  | { kind: 'stop_area'; key: string };

/** Human A → B (or stop name); never a raw stop / area code. */
export function blockConsentLabel(
  pending: PendingBlock,
  topo: Topology | null,
): string {
  if (pending.kind === 'edge') {
    const e = topo?.edges.find((x) => x.id === pending.key);
    if (e) {
      return humanEdgeLabel(e.from_name || e.from, e.to_name || e.to);
    }
    const [fromId, toId] = splitEdgeKey(pending.key);
    const fromStop = topo?.stops.find((s) => s.id === fromId);
    const toStop = topo?.stops.find((s) => s.id === toId);
    return humanEdgeLabel(fromStop?.name, toStop?.name);
  }
  const stop = topo?.stops.find((s) => s.area_key === pending.key);
  return humanStopLabel(stop?.name);
}

function splitEdgeKey(key: string): [string, string] {
  const i = key.indexOf('>');
  if (i < 0) return [key, ''];
  return [key.slice(0, i), key.slice(i + 1)];
}
