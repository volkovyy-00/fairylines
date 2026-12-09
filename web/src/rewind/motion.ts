/**
 * Look-ahead tram motion for REPLAY: lerp between previous and next recorded
 * fixes at continuous replay_time. Jump when gap is huge; hold when no next.
 */

import type { ReplayVehicle } from './types';

/** Jump instead of glide when consecutive fixes are farther than this. */
export const JUMP_DIST_M = 300;
/** Jump instead of glide when consecutive fixes are farther apart in time. */
export const JUMP_GAP_MS = 5 * 60_000;

const R = 6_371_000;

export type MotionFix = {
  ms: number;
  lat: number;
  lon: number;
  line: string;
};

/** Great-circle distance in metres (local copy — rewind must not import map/). */
export function haversineM(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const φ1 = (lat1 * Math.PI) / 180;
  const φ2 = (lat2 * Math.PI) / 180;
  const Δφ = ((lat2 - lat1) * Math.PI) / 180;
  const Δλ = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(Δφ / 2) ** 2 + Math.cos(φ1) * Math.cos(φ2) * Math.sin(Δλ / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(a)));
}

/**
 * Binary search: last index with fixes[i].ms <= t, or -1 if all are after t.
 */
export function prevFixIndex(fixes: MotionFix[], t: number): number {
  let lo = 0;
  let hi = fixes.length - 1;
  let ans = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (fixes[mid]!.ms <= t) {
      ans = mid;
      lo = mid + 1;
    } else {
      hi = mid - 1;
    }
  }
  return ans;
}

/**
 * Draw position for one tram at continuous replay_time.
 * - prev + next → linear interpolation (look-ahead)
 * - no next → hold at prev
 * - gap >300 m or >5 min → jump (hold prev until next.ms, then snap)
 * - no prev yet → omit (not appeared)
 */
export function sampleVehicleAt(
  vehicleId: string,
  fixes: MotionFix[],
  replayTime: number,
): ReplayVehicle | null {
  if (fixes.length === 0) return null;
  const i = prevFixIndex(fixes, replayTime);
  if (i < 0) return null; // not appeared yet
  const prev = fixes[i]!;
  const next = i + 1 < fixes.length ? fixes[i + 1]! : null;

  if (!next) {
    return { vehicle_id: vehicleId, line: prev.line, lat: prev.lat, lon: prev.lon };
  }

  const dt = next.ms - prev.ms;
  if (dt <= 0) {
    return { vehicle_id: vehicleId, line: next.line, lat: next.lat, lon: next.lon };
  }

  const dist = haversineM(prev.lat, prev.lon, next.lat, next.lon);
  if (dist > JUMP_DIST_M || dt > JUMP_GAP_MS) {
    // Jump: hold previous until the next fix's timestamp.
    return { vehicle_id: vehicleId, line: prev.line, lat: prev.lat, lon: prev.lon };
  }

  const u = Math.min(1, Math.max(0, (replayTime - prev.ms) / dt));
  return {
    vehicle_id: vehicleId,
    line: u < 1 ? prev.line : next.line,
    lat: prev.lat + (next.lat - prev.lat) * u,
    lon: prev.lon + (next.lon - prev.lon) * u,
  };
}

/** Sample every vehicle that has a prev fix at replay_time. */
export function sampleAllAt(
  byId: Map<string, MotionFix[]>,
  replayTime: number,
): ReplayVehicle[] {
  const out: ReplayVehicle[] = [];
  for (const [id, fixes] of byId) {
    const v = sampleVehicleAt(id, fixes, replayTime);
    if (v) out.push(v);
  }
  return out;
}

/**
 * Merge a step's vehicles into sorted-per-id fix lists.
 * Skips duplicate timestamps for the same id.
 */
export function ingestStepFixes(
  byId: Map<string, MotionFix[]>,
  ms: number,
  vehicles: ReplayVehicle[],
): void {
  for (const v of vehicles) {
    const fix: MotionFix = { ms, lat: v.lat, lon: v.lon, line: v.line };
    let list = byId.get(v.vehicle_id);
    if (!list) {
      list = [fix];
      byId.set(v.vehicle_id, list);
      continue;
    }
    const last = list[list.length - 1];
    if (last && last.ms === ms) {
      list[list.length - 1] = fix;
      continue;
    }
    if (last && last.ms < ms) {
      list.push(fix);
      continue;
    }
    // Out-of-order (rare): insert sorted.
    const i = prevFixIndex(list, ms);
    if (i >= 0 && list[i]!.ms === ms) {
      list[i] = fix;
    } else {
      list.splice(i + 1, 0, fix);
    }
  }
}
