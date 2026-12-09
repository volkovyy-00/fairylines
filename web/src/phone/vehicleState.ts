/**
 * Vehicle-state rules owned by 7.9 (map-api.ts): STANDING only in LIVE.
 * Between two consecutive fresh fixes ≤150 s apart, moved under 15 m → STANDING.
 * Longer gap keeps previous state. STALLED = member of an open (not CLEARED) jam.
 */

import { haversineM } from './format';
import type { LiveJam, LiveVehicle } from './types';

export type VehicleState = 'MOVING' | 'STANDING' | 'STALLED' | 'NO_SIGNAL';

export interface PrevFix {
  lat: number;
  lon: number;
  fix_ts: number;
  state: VehicleState;
}

const STANDING_M = 15;
const STANDING_GAP_S = 150;
const NO_SIGNAL_S = 300;
const TRAM_PREFIX = 'service-0-';

export function isTram(vehicleId: string | null | undefined): boolean {
  return typeof vehicleId === 'string' && vehicleId.startsWith(TRAM_PREFIX);
}

export function stalledMemberIds(jams: LiveJam[]): Set<string> {
  const ids = new Set<string>();
  for (const j of jams) {
    if (j.state === 'CLEARED') continue;
    for (const id of j.members) ids.add(id);
  }
  return ids;
}

export function judgeVehicle(
  v: LiveVehicle,
  prev: PrevFix | undefined,
  nowEpochS: number,
  stalled: Set<string>,
  dataMode: 'LIVE' | 'REPLAY',
  noSignalIds: Set<string>,
): VehicleState {
  if (stalled.has(v.vehicle_id)) return 'STALLED';
  if (noSignalIds.has(v.vehicle_id)) return 'NO_SIGNAL';
  if (nowEpochS - v.fix_ts >= NO_SIGNAL_S) return 'NO_SIGNAL';

  if (dataMode === 'REPLAY') {
    // Replay draws no STANDING
    return 'MOVING';
  }

  if (!prev) return 'MOVING';
  const gap = v.fix_ts - prev.fix_ts;
  if (gap <= 0) return prev.state === 'STANDING' ? 'STANDING' : 'MOVING';
  if (gap > STANDING_GAP_S) return prev.state; // keep previous
  const dist = haversineM(
    { lat: prev.lat, lon: prev.lon },
    { lat: v.lat, lon: v.lon },
  );
  return dist < STANDING_M ? 'STANDING' : 'MOVING';
}
