import { describe, expect, it } from 'vitest';
import { buildSeedFrames, type SeedStep } from './liveSeed';
import type { MapVehicle, VehicleFrame } from './mapTypes';

const T = Date.parse('2026-12-09T17:00:00+01:00');

function step(sAgo: number, pos: Record<string, [number, number]>): SeedStep {
  return {
    tsMs: T - sAgo * 1000,
    pos: new Map(Object.entries(pos).map(([id, [lat, lon]]) => [id, { lat, lon }])),
  };
}

function veh(id: string, lat: number, lon: number, fix_ts: number): MapVehicle {
  return {
    vehicle_id: id,
    line: '9',
    lat,
    lon,
    bearing: null,
    state: 'MOVING',
    fix_ts,
  } as MapVehicle;
}

function frameOf(vehicles: MapVehicle[]): VehicleFrame {
  return { mode: 'LIVE', ts: new Date(T).toISOString(), vehicles, flags: [] };
}

const fixOf = (v: MapVehicle) => (v as unknown as { fix_ts: number }).fix_ts;

describe('buildSeedFrames', () => {
  it('replays each tram’s recorded moves with back-dated, increasing fix_ts', () => {
    const steps = [
      step(90, { a: [50.0, 14.4] }),
      step(80, { a: [50.0, 14.4] }),
      step(50, { a: [50.001, 14.4] }),
      step(20, { a: [50.002, 14.4] }),
      step(10, { a: [50.002, 14.4] }),
    ];
    const frames = buildSeedFrames(steps, frameOf([veh('a', 50.002, 14.4, 5000)]));
    expect(frames).toHaveLength(3);
    const rows = frames.map((f) => f.vehicles[0]!);
    expect(rows.map((r) => r.lat)).toEqual([50.0, 50.001, 50.002]);
    // Newest recorded position is the live fix itself → live frame is "same fix".
    expect(rows.map(fixOf)).toEqual([5000 - 70, 5000 - 30, 5000]);
  });

  it('keeps a newer live fix after the recorded ones', () => {
    const steps = [step(60, { a: [50.0, 14.4] }), step(30, { a: [50.001, 14.4] })];
    const frames = buildSeedFrames(steps, frameOf([veh('a', 50.003, 14.4, 5000)]));
    const fixes = frames.map((f) => fixOf(f.vehicles[0]!));
    expect(fixes).toEqual([4940, 4970]);
    expect(Math.max(...fixes)).toBeLessThan(5000);
  });

  it('every frame carries every live tram; unseeded trams stay at the live fix', () => {
    const steps = [
      step(60, { a: [50.0, 14.4], still: [50.1, 14.5] }),
      step(30, { a: [50.001, 14.4], still: [50.1, 14.5] }),
    ];
    const live = [
      veh('a', 50.001, 14.4, 5000),
      veh('still', 50.1, 14.5, 4000),
      veh('new', 50.2, 14.6, 4990),
    ];
    const frames = buildSeedFrames(steps, frameOf(live));
    expect(frames).toHaveLength(2);
    for (const f of frames) {
      expect(f.vehicles.map((v) => v.vehicle_id)).toEqual(['a', 'still', 'new']);
      expect(f.vehicles[1]).toBe(live[1]);
      expect(f.vehicles[2]).toBe(live[2]);
    }
  });

  it('returns no frames without history', () => {
    expect(buildSeedFrames([], frameOf([veh('a', 50, 14.4, 5000)]))).toEqual([]);
    expect(
      buildSeedFrames([step(30, { a: [50, 14.4] })], frameOf([veh('a', 50, 14.4, 5000)])),
    ).toEqual([]);
  });
});
