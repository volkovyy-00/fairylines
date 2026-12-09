import { describe, expect, it } from 'vitest';

import {
  BLOCK_BAR_HALF_M,
  buildUpstreamFromStop,
  buildUpstreamGeom,
  linesChipLabel,
  queueStuckLabel,
  shortBlockBar,
  sliceLineM,
  spacedAlong,
} from './queueDraw';
import { lineLengthM } from './geo';
import type { TopoEdge } from './types';

function edge(
  id: string,
  from: string,
  to: string,
  geom: [number, number][],
): TopoEdge {
  return {
    id,
    from,
    to,
    from_name: from,
    to_name: to,
    lines: ['11'],
    length_m: lineLengthM(geom),
    geom,
  };
}

describe('sliceLineM / shortBlockBar', () => {
  const geom: [number, number][] = [
    [50.0, 14.0],
    [50.0, 14.001],
    [50.0, 14.002],
  ];

  it('slices a prefix to the requested metres', () => {
    const part = sliceLineM(geom, 0, 70);
    expect(lineLengthM(part)).toBeGreaterThan(65);
    expect(lineLengthM(part)).toBeLessThan(75);
  });

  it('builds a short bar around the midpoint, not the whole edge', () => {
    const mid: [number, number] = [50.0, 14.001];
    const bar = shortBlockBar(geom, mid[0], mid[1]);
    const full = lineLengthM(geom);
    const barLen = lineLengthM(bar);
    expect(barLen).toBeLessThan(full / 2);
    expect(barLen).toBeGreaterThan(BLOCK_BAR_HALF_M);
    expect(barLen).toBeLessThan(BLOCK_BAR_HALF_M * 2 + 5);
  });
});

describe('buildUpstreamGeom', () => {
  it('grows upstream from the block by queue_m metres', () => {
    const seedGeom: [number, number][] = [
      [50.0, 14.0],
      [50.0, 14.002],
      [50.0, 14.004],
    ];
    const feedGeom: [number, number][] = [
      [50.0, 13.997],
      [50.0, 14.0],
    ];
    const seed = edge('A>B', 'A', 'B', seedGeom);
    const feed = edge('C>A', 'C', 'A', feedGeom);
    const map = new Map<string, TopoEdge>([
      [seed.id, seed],
      [feed.id, feed],
    ]);
    const queue = buildUpstreamGeom(map, 'A>B', 50.0, 14.0035, 245, new Set(['A>B', 'C>A']));
    const len = lineLengthM(queue);
    expect(len).toBeGreaterThan(230);
    expect(len).toBeLessThan(260);
    expect(queue[0]![1]).toBeGreaterThan(queue[queue.length - 1]![1]);
  });

  it('returns empty when queue_m is 0', () => {
    const seed = edge('A>B', 'A', 'B', [
      [50.0, 14.0],
      [50.0, 14.002],
    ]);
    const map = new Map([[seed.id, seed]]);
    expect(buildUpstreamGeom(map, 'A>B', 50.0, 14.001, 0, new Set())).toEqual([]);
  });

  it('grows into a stop along arriving edges only', () => {
    const leave = edge('A>B', 'A', 'B', [
      [50.0, 14.0],
      [50.0, 14.002],
    ]);
    const arrive = edge('C>A', 'C', 'A', [
      [50.0, 13.997],
      [50.0, 14.0],
    ]);
    const map = new Map<string, TopoEdge>([
      [leave.id, leave],
      [arrive.id, arrive],
    ]);
    const queue = buildUpstreamFromStop(map, new Set(['A']), 150, new Set(['C>A']));
    expect(lineLengthM(queue)).toBeGreaterThan(100);
    expect(queue.every(([, lon]) => lon <= 14.0 + 1e-9)).toBe(true);
  });
});

describe('spacedAlong / labels', () => {
  it('places N bulbs evenly along the queue', () => {
    const geom: [number, number][] = [
      [50.0, 14.0],
      [50.0, 14.004],
    ];
    const pts = spacedAlong(geom, 7);
    expect(pts).toHaveLength(7);
    for (let i = 1; i < pts.length; i++) {
      expect(pts[i]![1]).toBeGreaterThan(pts[i - 1]![1]);
    }
  });

  it('formats the stuck label and line chips', () => {
    expect(queueStuckLabel(7, 245)).toBe('7 trams stuck · 245 m');
    expect(queueStuckLabel(1, 35)).toBe('1 tram stuck · 35 m');
    expect(linesChipLabel(['11', '13'])).toBe('Lines 11 · 13');
    expect(linesChipLabel([])).toBe('Lines —');
  });
});
