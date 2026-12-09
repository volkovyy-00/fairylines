import { describe, expect, it } from 'vitest';
import { decodeChunkAllSteps, decodeChunkAt, prefetchKeys } from './chunk';
import type { Chunk } from './types';

/** Minimal chunk shaped like lake-built files: mass null at d[0], then absolute re-seeds. */
function buggyChunk(): Chunk {
  return {
    v: 1,
    day: '2026-11-30',
    start: '2026-11-30T11:40:00+01:00',
    step_s: 10,
    veh: [
      ['service-0-1', 'L1', 't1'],
      ['service-0-2', 'L2', 't2'],
      ['service-0-3', 'L3', 't3'],
    ],
    f0: [
      [5_008_000, 1_440_000],
      [5_009_000, 1_441_000],
      [5_010_000, 1_442_000],
    ],
    d: [
      [
        [0, null],
        [1, null],
        [2, null],
      ],
      [],
      [
        [0, 5_008_100, 1_440_100],
        [1, 5_009_100, 1_441_100],
      ],
      [
        [0, null],
        [1, null],
      ],
      [[0, 20, 30]],
    ],
  };
}

describe('decodeChunkAt', () => {
  it('keeps f0 vehicles at step 0', () => {
    const c = buggyChunk();
    const start = Date.parse(c.start);
    const out = decodeChunkAt(c, start);
    expect(out.vehicles).toHaveLength(3);
    expect(out.vehicles[0]?.lat).toBeCloseTo(50.08, 5);
  });

  it('does not wipe the network on a mass-null builder clear', () => {
    const c = buggyChunk();
    const start = Date.parse(c.start);
    // 10 s in → would apply d[0] all-nulls under the naive reader
    const out = decodeChunkAt(c, start + 10_000);
    expect(out.vehicles).toHaveLength(3);
  });

  it('accepts absolute re-seeds and keeps carried vehicles', () => {
    const c = buggyChunk();
    const start = Date.parse(c.start);
    const out = decodeChunkAt(c, start + 30_000); // after d[0], empty d[1], abs d[2]
    // idx 0+1 re-seeded; idx 2 still carried from f0
    expect(out.vehicles).toHaveLength(3);
    const v0 = out.vehicles.find((v) => v.vehicle_id === 'service-0-1');
    expect(v0?.lat).toBeCloseTo(50.081, 5);
    expect(v0?.lon).toBeCloseTo(14.401, 5);
  });

  it('applies small deltas once a position exists', () => {
    const c = buggyChunk();
    const start = Date.parse(c.start);
    // through abs re-seed at d[2], skip mass null d[3], apply delta d[4]
    const out = decodeChunkAt(c, start + 50_000);
    expect(out.vehicles.length).toBeGreaterThanOrEqual(2);
    const v0 = out.vehicles.find((v) => v.vehicle_id === 'service-0-1');
    expect(v0?.lat).toBeCloseTo(50.0812, 5);
    expect(v0?.lon).toBeCloseTo(14.4013, 5);
  });

  it('decodeChunkAllSteps returns f0 plus each delta step', () => {
    const c = buggyChunk();
    const steps = decodeChunkAllSteps(c);
    // f0 + d.length steps
    expect(steps).toHaveLength(c.d.length + 1);
    expect(steps[0]?.vehicles).toHaveLength(3);
    expect(steps[0]?.tsMs).toBe(Date.parse(c.start));
  });

  it('prefetchKeys includes current and ~2 min ahead', () => {
    const ms = Date.parse('2026-12-02T09:53:20+01:00');
    const keys = prefetchKeys(ms, 60);
    expect(keys.some((k) => k.hhmm === '0950' || k.hhmm === '0955')).toBe(true);
    expect(keys.length).toBeGreaterThanOrEqual(2);
  });
});
