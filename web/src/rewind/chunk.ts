/**
 * Rebuild a vehicle frame from a 5-min chunk (contracts/chunks.md).
 * Carry last position forward inside a recorded stretch; never across a gap
 * (caller must pass empty when honesty says gap / before_first).
 */

import type { Chunk, ChunkDelta, ReplayVehicle } from './types';
import { parseIsoMs, pragueDay, chunkHHMM, snapTo10s } from './time';

export type DecodedStep = {
  tsMs: number;
  tsIso: string;
  vehicles: ReplayVehicle[];
};

function lineFromRouteId(routeId: string): string {
  return routeId.startsWith('L') ? routeId.slice(1) : routeId;
}

/** Step index k for time `ms` inside this chunk (0 = f0). */
export function stepIndexAt(chunk: Chunk, ms: number): number {
  const start = parseIsoMs(chunk.start);
  if (!Number.isFinite(start)) return 0;
  const stepS = chunk.step_s || 10;
  const raw = Math.floor((ms - start) / (stepS * 1000));
  const max = chunk.d.length; // steps 0..d.length
  return Math.max(0, Math.min(max, raw));
}

/**
 * Apply f0 + d[0..k-1] and return vehicles at step k.
 * Positions are degrees; bearing is never set (replay dots).
 */
export function decodeChunkAt(chunk: Chunk, ms: number): DecodedStep {
  const start = parseIsoMs(chunk.start);
  const stepS = chunk.step_s || 10;
  const k = stepIndexAt(chunk, ms);
  const tsMs = start + k * stepS * 1000;

  type Pos = { latE5: number; lonE5: number };
  const pos = new Map<number, Pos>();

  for (let i = 0; i < chunk.f0.length; i++) {
    const row = chunk.f0[i];
    if (row == null) continue;
    pos.set(i, { latE5: row[0], lonE5: row[1] });
  }

  for (let s = 0; s < k; s++) {
    const deltas: ChunkDelta[] = chunk.d[s] ?? [];
    for (const row of deltas) {
      const idx = row[0];
      if (row.length === 2 && row[1] === null) {
        pos.delete(idx);
        continue;
      }
      if (row.length >= 3) {
        const dlat = row[1] as number;
        const dlon = row[2] as number;
        const cur = pos.get(idx);
        if (cur) {
          cur.latE5 += dlat;
          cur.lonE5 += dlon;
        } else {
          // Appear mid-chunk: treat as absolute if no prior (defensive).
          pos.set(idx, { latE5: dlat, lonE5: dlon });
        }
      }
    }
  }

  const vehicles: ReplayVehicle[] = [];
  for (const [idx, p] of pos) {
    const veh = chunk.veh[idx];
    if (!veh) continue;
    vehicles.push({
      vehicle_id: veh[0],
      line: lineFromRouteId(veh[1]),
      lat: p.latE5 / 100_000,
      lon: p.lonE5 / 100_000,
    });
  }

  const tsIso = new Date(tsMs).toISOString();
  return { tsMs, tsIso, vehicles };
}

/** Chunk address for a Prague moment. */
export function chunkKeyFor(ms: number): { day: string; hhmm: string } {
  const snapped = snapTo10s(ms);
  return { day: pragueDay(snapped), hhmm: chunkHHMM(snapped) };
}

/** Advance one chunk step (10 s of recording) from `ms`. */
export function nextStepMs(ms: number, stepS = 10): number {
  return snapTo10s(ms) + stepS * 1000;
}

/** Prefetch keys: 1 ahead at 1x/10x, 2 ahead at 60x. */
export function prefetchKeys(
  ms: number,
  speed: 1 | 10 | 60,
): { day: string; hhmm: string }[] {
  const ahead = speed === 60 ? 2 : 1;
  const keys: { day: string; hhmm: string }[] = [];
  let t = snapTo10s(ms);
  const seen = new Set<string>();
  // Current chunk + N ahead
  for (let i = 0; i <= ahead; i++) {
    const key = chunkKeyFor(t + i * 5 * 60 * 1000);
    const id = `${key.day}/${key.hhmm}`;
    if (!seen.has(id)) {
      seen.add(id);
      keys.push(key);
    }
  }
  return keys;
}
