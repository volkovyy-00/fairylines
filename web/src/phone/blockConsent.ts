/**
 * Pending track selection before WHAT-IF (owner override: consent before block).
 */

import type { Topology } from './mapTypes';

export type PendingBlock =
  | { kind: 'edge'; key: string }
  | { kind: 'stop_area'; key: string };

/** Human A → B (or stop name); codes only when topology has no names yet. */
export function blockConsentLabel(
  pending: PendingBlock,
  topo: Topology | null,
): string {
  if (pending.kind === 'edge') {
    const e = topo?.edges.find((x) => x.id === pending.key);
    const from =
      (e?.from_name && e.from_name.trim()) ||
      e?.from ||
      splitEdgeKey(pending.key)[0] ||
      pending.key;
    const to =
      (e?.to_name && e.to_name.trim()) ||
      e?.to ||
      splitEdgeKey(pending.key)[1] ||
      '';
    return to ? `${from} → ${to}` : from;
  }
  const stop = topo?.stops.find((s) => s.area_key === pending.key);
  const name = stop?.name?.trim();
  if (name) return name;
  return pending.key.replace(/^area:/, '');
}

function splitEdgeKey(key: string): [string, string] {
  const i = key.indexOf('>');
  if (i < 0) return [key, ''];
  return [key.slice(0, i), key.slice(i + 1)];
}
