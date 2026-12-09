/**
 * LIVE cold start: pre-fill every tram's glide with its last ~90 s of
 * recorded positions (today's open 10 s chunk), so dots drift from the
 * first frame instead of sitting still until their next GPS fix (~50 s).
 *
 * Only observed positions are used — nothing is extrapolated.
 */

import { chunkKeyFor, decodeChunkAllSteps, fetchChunk } from '../rewind';
import type { MapVehicle, VehicleFrame } from './mapTypes';

/** How much recorded motion to queue ahead of the first LIVE frame. */
export const SEED_LOOKBACK_MS = 90_000;
/** Never hold the first LIVE frame longer than this for the seed fetch. */
export const SEED_WAIT_MS = 2_500;
/** Seed frames per start (90 s of 10 s steps, plus slack). */
const MAX_SEED_FRAMES = 12;
/** Same position within ~1 m (chunk and live both carry 5 decimals). */
const SAME_POS_DEG = 0.000015;

export type SeedStep = {
  tsMs: number;
  pos: Map<string, { lat: number; lon: number }>;
};

type Point = { tsMs: number; lat: number; lon: number };

/** Recorded 10 s steps in [nowMs − lookback, nowMs], oldest first. */
export async function fetchRecentSteps(
  nowMs: number,
  lookbackMs: number = SEED_LOOKBACK_MS,
): Promise<SeedStep[]> {
  const fromMs = nowMs - lookbackMs;
  const keys = [chunkKeyFor(fromMs), chunkKeyFor(nowMs)].filter(
    (k, i, a) => i === 0 || k.day !== a[0]!.day || k.hhmm !== a[0]!.hhmm,
  );
  // Uncached on purpose: today's open chunk is rewritten every poll.
  const chunks = await Promise.all(
    keys.map((k) => fetchChunk(k.day, k.hhmm).catch(() => null)),
  );
  const byTs = new Map<number, SeedStep>();
  for (const chunk of chunks) {
    if (!chunk) continue;
    for (const step of decodeChunkAllSteps(chunk)) {
      if (step.tsMs < fromMs || step.tsMs > nowMs) continue;
      if (step.vehicles.length === 0) continue;
      const pos = new Map<string, { lat: number; lon: number }>();
      for (const v of step.vehicles) pos.set(v.vehicle_id, { lat: v.lat, lon: v.lon });
      byTs.set(step.tsMs, { tsMs: step.tsMs, pos });
    }
  }
  return [...byTs.values()].sort((a, b) => a.tsMs - b.tsMs);
}

function samePos(a: { lat: number; lon: number }, b: { lat: number; lon: number }): boolean {
  return (
    Math.abs(a.lat - b.lat) <= SAME_POS_DEG && Math.abs(a.lon - b.lon) <= SAME_POS_DEG
  );
}

/**
 * Frames to feed map.setVehicles() before `frame` (oldest first): frame 0
 * places each tram where it was ~90 s ago, later frames add one recorded
 * move each. fix_ts is back-dated from the tram's live fix so createMap
 * glides every move over its own duration and treats the live frame as
 * "same fix" (or one more move).
 *
 * Returns [] when there is no usable history.
 */
export function buildSeedFrames(steps: SeedStep[], frame: VehicleFrame): VehicleFrame[] {
  if (steps.length === 0 || frame.vehicles.length === 0) return [];
  const liveMs = new Date(frame.ts).getTime();
  const perTram = new Map<string, (MapVehicle & { fix_ts: number })[]>();
  let depth = 0;

  for (const v of frame.vehicles) {
    const fix = (v as unknown as { fix_ts?: unknown }).fix_ts;
    if (typeof fix !== 'number' || !Number.isFinite(fix)) continue;

    // Change points: each distinct recorded position with the step it appeared at.
    const pts: Point[] = [];
    for (const step of steps) {
      const p = step.pos.get(v.vehicle_id);
      if (!p) continue;
      const last = pts.at(-1);
      if (last && samePos(last, p)) continue;
      pts.push({ tsMs: step.tsMs, lat: p.lat, lon: p.lon });
    }
    if (pts.length === 0) continue;
    const last = pts.at(-1)!;
    const liveIsLast = samePos(last, v);
    if (liveIsLast && pts.length === 1) continue; // has not moved: nothing to seed
    // Anchor recorded times on the live fix so fix_ts stays strictly increasing.
    const anchorMs = liveIsLast ? last.tsMs : Number.isFinite(liveMs) ? liveMs : last.tsMs + 10_000;
    const rows: (MapVehicle & { fix_ts: number })[] = [];
    let prevFix = -Infinity;
    for (const p of pts) {
      let f = fix - Math.round((anchorMs - p.tsMs) / 1000);
      if (!liveIsLast) f = Math.min(f, fix - 1);
      if (f <= prevFix) f = prevFix + 1;
      if (f > fix) break;
      prevFix = f;
      rows.push({ ...v, lat: p.lat, lon: p.lon, fix_ts: f });
    }
    if (rows.length === 0) continue;
    const kept = rows.slice(-MAX_SEED_FRAMES);
    perTram.set(v.vehicle_id, kept);
    depth = Math.max(depth, kept.length);
  }
  if (depth === 0) return [];

  const frames: VehicleFrame[] = [];
  for (let j = 0; j < depth; j++) {
    frames.push({
      mode: frame.mode,
      ts: frame.ts,
      flags: frame.flags,
      // Every frame carries every live tram (createMap drops ids missing from a frame).
      vehicles: frame.vehicles.map((v) => {
        const rows = perTram.get(v.vehicle_id);
        return rows ? rows[Math.min(j, rows.length - 1)]! : v;
      }),
    });
  }
  return frames;
}
