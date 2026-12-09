import { describe, expect, it } from 'vitest';
import {
  JUMP_DIST_M,
  JUMP_GAP_MS,
  haversineM,
  ingestStepFixes,
  prevFixIndex,
  sampleAllAt,
  sampleVehicleAt,
  type MotionFix,
} from './motion';

function fixesNear(): MotionFix[] {
  // ~50 m apart over 10 s — must glide
  return [
    { ms: 1_000, lat: 50.08, lon: 14.4, line: '1' },
    { ms: 11_000, lat: 50.0804, lon: 14.4, line: '1' },
  ];
}

describe('sampleVehicleAt', () => {
  it('lerps between prev and next at replay_time (look-ahead)', () => {
    const fixes = fixesNear();
    const mid = sampleVehicleAt('v1', fixes, 6_000);
    expect(mid).not.toBeNull();
    expect(mid!.lat).toBeCloseTo(50.08 + 0.0004 * 0.5, 6);
    expect(mid!.lon).toBeCloseTo(14.4, 6);
  });

  it('holds still when there is no next fix', () => {
    const fixes: MotionFix[] = [{ ms: 1_000, lat: 50.08, lon: 14.4, line: '9' }];
    const held = sampleVehicleAt('v1', fixes, 60_000);
    expect(held).toEqual({
      vehicle_id: 'v1',
      line: '9',
      lat: 50.08,
      lon: 14.4,
    });
  });

  it('omits vehicles that have not appeared yet', () => {
    const fixes = fixesNear();
    expect(sampleVehicleAt('v1', fixes, 500)).toBeNull();
  });

  it('jumps (holds prev) when distance > 300 m', () => {
    const fixes: MotionFix[] = [
      { ms: 0, lat: 50.08, lon: 14.4, line: '1' },
      { ms: 10_000, lat: 50.09, lon: 14.4, line: '1' }, // ~1.1 km
    ];
    expect(haversineM(50.08, 14.4, 50.09, 14.4)).toBeGreaterThan(JUMP_DIST_M);
    const mid = sampleVehicleAt('v1', fixes, 5_000);
    expect(mid!.lat).toBeCloseTo(50.08, 6);
    expect(mid!.lon).toBeCloseTo(14.4, 6);
  });

  it('jumps (holds prev) when time gap > 5 min', () => {
    const fixes: MotionFix[] = [
      { ms: 0, lat: 50.08, lon: 14.4, line: '1' },
      { ms: JUMP_GAP_MS + 1, lat: 50.0801, lon: 14.4, line: '1' },
    ];
    const mid = sampleVehicleAt('v1', fixes, JUMP_GAP_MS / 2);
    expect(mid!.lat).toBeCloseTo(50.08, 6);
  });
});

describe('prevFixIndex / ingest / sampleAllAt', () => {
  it('finds the last fix at or before t', () => {
    const fixes = fixesNear();
    expect(prevFixIndex(fixes, 1_000)).toBe(0);
    expect(prevFixIndex(fixes, 11_000)).toBe(1);
    expect(prevFixIndex(fixes, 500)).toBe(-1);
  });

  it('ingests steps and samples the fleet', () => {
    const byId = new Map<string, MotionFix[]>();
    ingestStepFixes(byId, 0, [
      { vehicle_id: 'a', line: '1', lat: 50.08, lon: 14.4 },
      { vehicle_id: 'b', line: '2', lat: 50.09, lon: 14.41 },
    ]);
    ingestStepFixes(byId, 10_000, [
      { vehicle_id: 'a', line: '1', lat: 50.0804, lon: 14.4 },
    ]);
    const at = sampleAllAt(byId, 5_000);
    expect(at).toHaveLength(2);
    const a = at.find((v) => v.vehicle_id === 'a');
    expect(a!.lat).toBeCloseTo(50.08 + 0.0002, 6);
    const b = at.find((v) => v.vehicle_id === 'b');
    expect(b!.lat).toBeCloseTo(50.09, 6); // hold — no next
  });
});
