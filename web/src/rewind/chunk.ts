/**
 * Rebuild a vehicle frame from a 5-min chunk (contracts/chunks.md).
 * Carry last position forward inside a recorded stretch; never across a gap
 * (caller must pass empty when honesty says gap / before_first).
 *
 * Lake-built chunks currently emit a mass `[idx,null]` clear on any missing
 * exact 10 s timestamp (builder treats it as a gap). Real gaps are already
 * handled via `gaps[]` + honesty; those mass clears would wipe the network
 * after step 0. Skip all-null steps and accept absolute re-seeds mid-chunk.
 */

import type { Chunk, ChunkDelta, ReplayVehicle } from './types';
import { parseIsoMs, pragueDay, chunkHHMM, snapTo10s } from './time';

export type DecodedStep = {
  tsMs: number;
  tsIso: string;
  vehicles: ReplayVehicle[];
};

/** ~0.5° — larger than any 10 s tram move; smaller than a lat/lon e5 absolute. */
const ABSOLUTE_E5 = 50_000;

function lineFromRouteId(routeId: string): string {
  return routeId.startsWith('L') ? routeId.slice(1) : routeId;
}

function isAllNullClears(deltas: ChunkDelta[]): boolean {
  if (deltas.length === 0) return false;
  return deltas.every((row) => row.length === 2 && row[1] === null);
}

function applyDelta(
  pos: Map<number, { latE5: number; lonE5: number }>,
  row: ChunkDelta,
): void {
  const idx = row[0];
  if (row.length === 2 && row[1] === null) {
    pos.delete(idx);
    return;
  }
  if (row.length < 3) return;
  const a = row[1] as number;
  const b = row[2] as number;
  const cur = pos.get(idx);
  // Absolute seed: first appear, or builder re-seed after a clear (|coord| ≫ delta).
  if (!cur || Math.abs(a) > ABSOLUTE_E5 || Math.abs(b) > ABSOLUTE_E5) {
    pos.set(idx, { latE5: a, lonE5: b });
    return;
  }
  cur.latE5 += a;
  cur.lonE5 += b;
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
    // All-null step = lake builder's "missing exact timestamp" wipe (or a pure
    // retention sweep). Real recorder holes are gated by gaps[] before decode.
    // Carry last positions forward instead of erasing the network.
    if (isAllNullClears(deltas)) {
      continue;
    }
    for (const row of deltas) {
      applyDelta(pos, row);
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

/** Prefetch horizon: keep the next ~2 min of replay time warm (chunk boundaries). */
export const PREFETCH_AHEAD_MS = 2 * 60 * 1000;

/**
 * Prefetch keys covering current moment through ~2 min of replay time ahead.
 * Speed does not shrink the horizon — 60× still needs the next chunk ready.
 */
export function prefetchKeys(
  ms: number,
  _speed?: 1 | 10 | 60,
): { day: string; hhmm: string }[] {
  const keys: { day: string; hhmm: string }[] = [];
  const seen = new Set<string>();
  const start = snapTo10s(ms);
  const end = start + PREFETCH_AHEAD_MS;
  // Walk 5-min chunk grid from current through the horizon (inclusive).
  for (let t = start; t <= end; t += 5 * 60 * 1000) {
    const key = chunkKeyFor(t);
    const id = `${key.day}/${key.hhmm}`;
    if (!seen.has(id)) {
      seen.add(id);
      keys.push(key);
    }
  }
  // Ensure the chunk that contains `end` is included even if end lands mid-chunk.
  const endKey = chunkKeyFor(end);
  const endId = `${endKey.day}/${endKey.hhmm}`;
  if (!seen.has(endId)) keys.push(endKey);
  return keys;
}

/**
 * Decode every step in a chunk (f0 + each delta row) into vehicle snapshots.
 * Used to build look-ahead prev/next fix timelines without re-walking f0 per frame.
 */
export function decodeChunkAllSteps(chunk: Chunk): DecodedStep[] {
  const start = parseIsoMs(chunk.start);
  const stepS = chunk.step_s || 10;
  if (!Number.isFinite(start)) return [];

  type Pos = { latE5: number; lonE5: number };
  const pos = new Map<number, Pos>();

  for (let i = 0; i < chunk.f0.length; i++) {
    const row = chunk.f0[i];
    if (row == null) continue;
    pos.set(i, { latE5: row[0], lonE5: row[1] });
  }

  const steps: DecodedStep[] = [];
  const maxK = chunk.d.length; // steps 0..d.length

  const snapshot = (k: number): DecodedStep => {
    const tsMs = start + k * stepS * 1000;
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
    return { tsMs, tsIso: new Date(tsMs).toISOString(), vehicles };
  };

  steps.push(snapshot(0));
  for (let s = 0; s < maxK; s++) {
    const deltas: ChunkDelta[] = chunk.d[s] ?? [];
    if (!isAllNullClears(deltas)) {
      for (const row of deltas) applyDelta(pos, row);
    }
    steps.push(snapshot(s + 1));
  }
  return steps;
}
