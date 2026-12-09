import { describe, expect, it } from 'vitest';
import { haversineM } from './geo';
import { glideAdvance, glidePush, glideStart, pointAlong } from './glide';
import { buildTrackRouter, toGlidePath, type RouterEdge } from './trackPath';

/**
 * L-shaped line: A → B runs north 500 m, B → C runs east ~500 m.
 * C → B → A is the return track, 8 m to the side.
 */
const N = 0.0045; // ~500 m of latitude
const E = 0.007; // ~500 m of longitude at 50°N
const OFF = 0.00011; // ~8 m
const edges: RouterEdge[] = [
  { id: 'A>B', from: 'A', to: 'B', geom: [[50, 14], [50 + N, 14]] },
  { id: 'B>C', from: 'B', to: 'C', geom: [[50 + N, 14], [50 + N, 14 + E]] },
  { id: 'C2>B2', from: 'C2', to: 'B2', geom: [[50 + N + OFF, 14 + E], [50 + N + OFF, 14 - OFF]] },
  { id: 'B2>A2', from: 'B2', to: 'A2', geom: [[50 + N + OFF, 14 - OFF], [50, 14 - OFF]] },
];
const router = buildTrackRouter(edges);

describe('track router', () => {
  it('routes along one edge', () => {
    const p = router.route(50 + N * 0.2, 14, 50 + N * 0.8, 14)!;
    expect(p.len).toBeCloseTo(haversineM(50 + N * 0.2, 14, 50 + N * 0.8, 14), 0);
  });

  it('follows the corner instead of cutting it', () => {
    const a: [number, number] = [50 + N * 0.5, 14];
    const b: [number, number] = [50 + N, 14 + E * 0.5];
    const p = router.route(a[0], a[1], b[0], b[1])!;
    const chord = haversineM(a[0], a[1], b[0], b[1]);
    expect(p.len).toBeGreaterThan(chord * 1.3);
    // Half-way along the route the dot is at the corner, not inside the block.
    const mid = pointAlong(p, 0.5);
    expect(haversineM(mid[0], mid[1], 50 + N, 14)).toBeLessThan(5);
    expect(p.pts[0]).toEqual(a);
    expect(p.pts.at(-1)).toEqual(b);
  });

  it('uses the track that runs the right way', () => {
    // Southbound move next to the northbound track: must take B2 → A2.
    const p = router.route(50 + N * 0.8, 14 - OFF / 2, 50 + N * 0.2, 14 - OFF / 2)!;
    expect(p.len).toBeLessThan(320);
    for (const [, lon] of p.pts.slice(1, -1)) expect(lon).toBeCloseTo(14 - OFF, 6);
  });

  it('returns null off-network or when no plausible route exists', () => {
    expect(router.route(50.2, 14.2, 50.201, 14.2)).toBeNull();
    // One-way line with a dead end: nothing leads back against the direction.
    const oneWay = buildTrackRouter(edges.slice(0, 2));
    expect(oneWay.route(50 + N, 14 + E * 0.9, 50 + N * 0.1, 14)).toBeNull();
    // An absurd detour (all the way round) is refused; the caller glides the chord.
    expect(oneWay.route(50 + N * 0.9, 14, 50 + N * 0.1, 14)).toBeNull();
  });

  it('a routed glide stays on the wires and ends exactly on the fix', () => {
    const g = glideStart(50 + N * 0.5, 14, 1000);
    glidePush(g, 50 + N, 14 + E * 0.5, 1040, {
      jumpM: 1000,
      hintMs: 45_000,
      route: router.route,
    });
    expect(g.segs[0]!.path).toBeTruthy();
    let worst = 0;
    for (let t = 0; t < 400_000 && g.segs.length > 0; t += 100) {
      glideAdvance(g, 100);
      const onAB = Math.abs(g.lon - 14) * 71_500;
      const onBC = Math.abs(g.lat - (50 + N)) * 111_195;
      worst = Math.max(worst, Math.min(onAB, onBC));
    }
    expect(worst).toBeLessThan(1);
    expect([g.lat, g.lon]).toEqual([50 + N, 14 + E * 0.5]);
  });

  it('toGlidePath drops duplicate vertices', () => {
    const p = toGlidePath([[50, 14], [50, 14], [50.001, 14]]);
    expect(p.pts).toHaveLength(2);
    expect(p.cum[0]).toBe(0);
    expect(p.len).toBeCloseTo(111.2, 0);
  });
});
