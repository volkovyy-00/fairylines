import { describe, expect, it } from 'vitest';

import { haversineM } from './geo';
import { SNAP_HIDE_M, buildTrackSnapIndex } from './snapIndex';

describe('buildTrackSnapIndex', () => {
  // ~111 m east per 0.001° lon at lat 50; keep segments short and local.
  const track: [number, number][] = [
    [50.08, 14.42],
    [50.08, 14.421],
    [50.08, 14.422],
  ];

  it('snaps a near-off-track point onto the polyline', () => {
    const idx = buildTrackSnapIndex([track]);
    // ~11 m north of the middle of the first segment
    const lat = 50.08 + 0.0001;
    const lon = 14.4205;
    const hit = idx.snap(lat, lon);
    expect(hit).not.toBeNull();
    expect(hit!.distM).toBeLessThan(SNAP_HIDE_M);
    expect(hit!.lat).toBeCloseTo(50.08, 5);
    expect(hit!.lon).toBeCloseTo(14.4205, 5);
  });

  it(`returns null when farther than ${SNAP_HIDE_M} m (depot/garage)`, () => {
    const idx = buildTrackSnapIndex([track]);
    // ~200 m north
    const lat = 50.08 + 0.0018;
    const lon = 14.421;
    const raw = haversineM(50.08, 14.421, lat, lon);
    expect(raw).toBeGreaterThan(SNAP_HIDE_M);
    expect(idx.snap(lat, lon)).toBeNull();
  });

  it('honours an explicit maxM', () => {
    const idx = buildTrackSnapIndex([track]);
    const lat = 50.08 + 0.0003; // ~33 m
    const lon = 14.421;
    expect(idx.snap(lat, lon, 20)).toBeNull();
    expect(idx.snap(lat, lon, 50)).not.toBeNull();
  });

  it('finds the nearest of several tracks', () => {
    const other: [number, number][] = [
      [50.081, 14.42],
      [50.081, 14.422],
    ];
    const idx = buildTrackSnapIndex([track, other]);
    const hit = idx.snap(50.0802, 14.421);
    expect(hit).not.toBeNull();
    // Closer to the south track at lat 50.08
    expect(hit!.lat).toBeCloseTo(50.08, 4);
  });

  it('returns null on empty geometry', () => {
    expect(buildTrackSnapIndex([]).snap(50.08, 14.42)).toBeNull();
    expect(buildTrackSnapIndex([[]]).snap(50.08, 14.42)).toBeNull();
  });
});
