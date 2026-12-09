/**
 * Pick the observed[] minute for the replay handle (SPEC: handle's minute).
 * Never default to the clearing tail (often n_queued: 0) when the handle is earlier.
 */

import type { ObservedMinute } from './types';

/** Epoch ms from an observed / jam ISO timestamp. */
export function observedTsMs(ts: string): number {
  const ms = Date.parse(ts);
  return Number.isFinite(ms) ? ms : NaN;
}

/**
 * Latest observed minute at or before handleMs.
 * If the handle is before the first sample, return the first (same Prague minute
 * as featured open at t_detect before the first lake tick).
 */
export function pickObservedMinute(
  observed: ObservedMinute[],
  handleMs: number,
): ObservedMinute | null {
  if (!observed.length || !Number.isFinite(handleMs)) return null;

  let best: ObservedMinute | null = null;
  let first: ObservedMinute | null = null;
  let firstMs = Infinity;

  for (const o of observed) {
    const ms = observedTsMs(o.ts);
    if (!Number.isFinite(ms)) continue;
    if (ms < firstMs) {
      firstMs = ms;
      first = o;
    }
    if (ms <= handleMs && (best == null || ms >= observedTsMs(best.ts))) {
      best = o;
    }
  }

  return best ?? first;
}

/** Stuck / queued count for sheet hero from one observed minute. */
export function observedStuckCount(obs: ObservedMinute | null | undefined): number {
  if (!obs) return 0;
  if (obs.n_queued > 0) return obs.n_queued;
  // Clearing minutes may keep a lone vehicle with n_queued 0 — still show stuck.
  return obs.vehicles.length;
}
