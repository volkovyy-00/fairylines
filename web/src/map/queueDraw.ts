import { haversineM, lineLengthM, pointAlong } from './geo';
import type { TopoEdge } from './types';

/** Short bar half-length around the block mark (full bar ≈ 36 m). */
export const BLOCK_BAR_HALF_M = 18;

/** Reverse a [lat, lon] polyline. */
export function reverseGeom(geom: [number, number][]): [number, number][] {
  return geom.slice().reverse();
}

/** Distance along geom to the point nearest (lat, lon), in metres. */
export function distAlongNearest(
  geom: [number, number][],
  lat: number,
  lon: number,
): number {
  if (geom.length === 0) return 0;
  let best = Infinity;
  let bestAlong = 0;
  let along = 0;
  for (let i = 0; i < geom.length; i++) {
    if (i > 0) {
      along += haversineM(geom[i - 1][0], geom[i - 1][1], geom[i][0], geom[i][1]);
    }
    const d = haversineM(lat, lon, geom[i][0], geom[i][1]);
    if (d < best) {
      best = d;
      bestAlong = along;
    }
  }
  along = 0;
  for (let i = 1; i < geom.length; i++) {
    const a = geom[i - 1];
    const b = geom[i];
    const seg = haversineM(a[0], a[1], b[0], b[1]);
    const midLat = ((a[0] + b[0]) / 2) * (Math.PI / 180);
    const mx = Math.cos(midLat);
    const ax = a[1] * mx;
    const ay = a[0];
    const bx = b[1] * mx;
    const by = b[0];
    const px = lon * mx;
    const py = lat;
    const dx = bx - ax;
    const dy = by - ay;
    const len2 = dx * dx + dy * dy;
    const t = len2 > 0 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / len2)) : 0;
    const qLat = a[0] + (b[0] - a[0]) * t;
    const qLon = a[1] + (b[1] - a[1]) * t;
    const d = haversineM(lat, lon, qLat, qLon);
    if (d < best) {
      best = d;
      bestAlong = along + seg * t;
    }
    along += seg;
  }
  return bestAlong;
}

/** Substring of a polyline from startM to endM along its length. */
export function sliceLineM(
  geom: [number, number][],
  startM: number,
  endM: number,
): [number, number][] {
  if (geom.length < 2) return geom.slice() as [number, number][];
  const len = lineLengthM(geom);
  const a = Math.max(0, Math.min(len, startM));
  const b = Math.max(0, Math.min(len, endM));
  if (b <= a) {
    const p = pointAlong(geom, a);
    return [p, p];
  }
  const out: [number, number][] = [pointAlong(geom, a)];
  let along = 0;
  for (let i = 1; i < geom.length; i++) {
    const seg = haversineM(geom[i - 1][0], geom[i - 1][1], geom[i][0], geom[i][1]);
    const next = along + seg;
    if (next > a && along < b) {
      if (along >= a && next <= b) {
        out.push([geom[i][0], geom[i][1]]);
      } else if (next > a && next <= b) {
        out.push([geom[i][0], geom[i][1]]);
      }
    }
    along = next;
  }
  const endPt = pointAlong(geom, b);
  const last = out[out.length - 1]!;
  if (last[0] !== endPt[0] || last[1] !== endPt[1]) out.push(endPt);
  return out;
}

/** Short red bar centred on (lat, lon) along the edge geom. */
export function shortBlockBar(
  geom: [number, number][],
  lat: number,
  lon: number,
  halfM = BLOCK_BAR_HALF_M,
): [number, number][] {
  if (geom.length < 2) return geom.slice() as [number, number][];
  const along = distAlongNearest(geom, lat, lon);
  return sliceLineM(geom, along - halfM, along + halfM);
}

/** Concatenate polylines, dropping a duplicate join vertex. */
export function concatGeoms(parts: [number, number][][]): [number, number][] {
  const out: [number, number][] = [];
  for (const part of parts) {
    for (const pt of part) {
      const last = out[out.length - 1];
      if (last && last[0] === pt[0] && last[1] === pt[1]) continue;
      out.push(pt);
    }
  }
  return out;
}

/**
 * Walk upstream from a block: reverse along the seed edge from the block
 * point toward `from`, then keep following edges that arrive at the current stop.
 */
export function buildUpstreamGeom(
  edgeById: Map<string, TopoEdge>,
  seedEdgeId: string,
  blockLat: number,
  blockLon: number,
  queueM: number,
  preferIds: Set<string>,
): [number, number][] {
  if (queueM <= 0) return [];
  const seed = edgeById.get(seedEdgeId);
  if (!seed || seed.geom.length < 2) return [];

  const along = distAlongNearest(seed.geom, blockLat, blockLon);
  const towardFrom = reverseGeom(sliceLineM(seed.geom, 0, along));
  const parts: [number, number][][] = [towardFrom];
  let have = lineLengthM(towardFrom);
  let tipStop = seed.from;
  const used = new Set<string>([seedEdgeId]);

  const incoming = (toStop: string): TopoEdge[] => {
    const all = [...edgeById.values()].filter(
      (e) => e.to === toStop && !used.has(e.id) && e.geom.length >= 2,
    );
    const preferred = all.filter((e) => preferIds.has(e.id));
    const pool = preferred.length > 0 ? preferred : all;
    return pool.sort((a, b) => b.length_m - a.length_m);
  };

  while (have < queueM) {
    const next = incoming(tipStop)[0];
    if (!next) break;
    used.add(next.id);
    const rev = reverseGeom(next.geom);
    parts.push(rev);
    have += lineLengthM(rev);
    tipStop = next.from;
  }

  const full = concatGeoms(parts);
  if (full.length < 2) return full;
  return sliceLineM(full, 0, queueM);
}

/**
 * Upstream queue for a stop-area block: grow along edges that arrive at the
 * stop platforms (not the leaving blocked cables).
 */
export function buildUpstreamFromStop(
  edgeById: Map<string, TopoEdge>,
  platformIds: Set<string>,
  queueM: number,
  preferIds: Set<string>,
): [number, number][] {
  if (queueM <= 0 || platformIds.size === 0) return [];
  const used = new Set<string>();
  const parts: [number, number][][] = [];
  let have = 0;
  const tips = new Set(platformIds);

  const pickIncoming = (): TopoEdge | null => {
    const all = [...edgeById.values()].filter(
      (e) => tips.has(e.to) && !used.has(e.id) && e.geom.length >= 2,
    );
    const preferred = all.filter((e) => preferIds.has(e.id));
    const pool = (preferred.length > 0 ? preferred : all).sort(
      (a, b) => b.length_m - a.length_m,
    );
    return pool[0] ?? null;
  };

  while (have < queueM) {
    const next = pickIncoming();
    if (!next) break;
    used.add(next.id);
    const rev = reverseGeom(next.geom);
    parts.push(rev);
    have += lineLengthM(rev);
    tips.add(next.from);
  }

  const full = concatGeoms(parts);
  if (full.length < 2) return full;
  return sliceLineM(full, 0, queueM);
}

/** Evenly spaced points along a polyline (excludes endpoints). */
export function spacedAlong(
  geom: [number, number][],
  n: number,
): [number, number][] {
  if (n <= 0 || geom.length === 0) return [];
  const len = lineLengthM(geom);
  if (len <= 0) {
    return Array.from({ length: n }, () => [geom[0][0], geom[0][1]] as [number, number]);
  }
  const out: [number, number][] = [];
  for (let i = 1; i <= n; i++) {
    out.push(pointAlong(geom, (len * i) / (n + 1)));
  }
  return out;
}

/** Map / sheet label: "7 trams stuck · 245 m". */
export function queueStuckLabel(held: number, queueM: number): string {
  const metres = Math.round(queueM);
  const tramWord = held === 1 ? 'tram' : 'trams';
  return `${held} ${tramWord} stuck · ${metres} m`;
}

/** Sheet chips: "Lines 11 · 13". */
export function linesChipLabel(lines: string[]): string {
  if (lines.length === 0) return 'Lines —';
  return `Lines ${lines.join(' · ')}`;
}
