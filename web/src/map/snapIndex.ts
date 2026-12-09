/**
 * Client-side grid index: snap GPS points to nearest tram-network geometry.
 * Hide (return null) when farther than SNAP_HIDE_M from any track.
 */

import { haversineM } from './geo';

/** Depot / garage / off-network: hide tram dots beyond this. */
export const SNAP_HIDE_M = 60;

/** ~100 m cells at mid-latitudes — cheap neighbour lookup for 60 m snaps. */
const CELL_DEG = 0.001;

export type SnapHit = { lat: number; lon: number; distM: number };

type Seg = { aLat: number; aLon: number; bLat: number; bLon: number };

export type TrackSnapIndex = {
  /** Nearest point on network within maxM, or null if farther (hide). */
  snap(lat: number, lon: number, maxM?: number): SnapHit | null;
};

function cellKey(i: number, j: number): string {
  return `${i}:${j}`;
}

function floorCell(lat: number, lon: number): [number, number] {
  return [Math.floor(lat / CELL_DEG), Math.floor(lon / CELL_DEG)];
}

/** Nearest point on segment AB to P, equirectangular local metres. */
function nearestOnSeg(
  lat: number,
  lon: number,
  s: Seg,
): { lat: number; lon: number; distM: number } {
  const midLat = ((s.aLat + s.bLat) / 2) * (Math.PI / 180);
  const mx = Math.cos(midLat);
  const ax = s.aLon * mx;
  const ay = s.aLat;
  const bx = s.bLon * mx;
  const by = s.bLat;
  const px = lon * mx;
  const py = lat;
  const dx = bx - ax;
  const dy = by - ay;
  const len2 = dx * dx + dy * dy;
  const t = len2 > 0 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / len2)) : 0;
  const qLat = s.aLat + (s.bLat - s.aLat) * t;
  const qLon = s.aLon + (s.bLon - s.aLon) * t;
  return { lat: qLat, lon: qLon, distM: haversineM(lat, lon, qLat, qLon) };
}

function addSegToCells(grid: Map<string, Seg[]>, s: Seg): void {
  const [i0, j0] = floorCell(s.aLat, s.aLon);
  const [i1, j1] = floorCell(s.bLat, s.bLon);
  const iMin = Math.min(i0, i1);
  const iMax = Math.max(i0, i1);
  const jMin = Math.min(j0, j1);
  const jMax = Math.max(j0, j1);
  for (let i = iMin; i <= iMax; i++) {
    for (let j = jMin; j <= jMax; j++) {
      const k = cellKey(i, j);
      let bucket = grid.get(k);
      if (!bucket) {
        bucket = [];
        grid.set(k, bucket);
      }
      bucket.push(s);
    }
  }
}

/**
 * Build a snap index from tram-network polylines ([lat, lon][]).
 * Segments are stored in a coarse lat/lon grid for O(nearby) queries.
 */
export function buildTrackSnapIndex(geoms: [number, number][][]): TrackSnapIndex {
  const grid = new Map<string, Seg[]>();
  for (const g of geoms) {
    for (let i = 1; i < g.length; i++) {
      const a = g[i - 1]!;
      const b = g[i]!;
      addSegToCells(grid, { aLat: a[0], aLon: a[1], bLat: b[0], bLon: b[1] });
    }
  }

  return {
    snap(lat: number, lon: number, maxM: number = SNAP_HIDE_M): SnapHit | null {
      if (grid.size === 0) return null;
      const [ci, cj] = floorCell(lat, lon);
      // Neighbour ring covers ~CELL_DEG; one ring is enough for 60 m with ~100 m cells.
      let best: SnapHit | null = null;
      const seen = new Set<Seg>();
      for (let di = -1; di <= 1; di++) {
        for (let dj = -1; dj <= 1; dj++) {
          const bucket = grid.get(cellKey(ci + di, cj + dj));
          if (!bucket) continue;
          for (const s of bucket) {
            if (seen.has(s)) continue;
            seen.add(s);
            const hit = nearestOnSeg(lat, lon, s);
            if (hit.distM > maxM) continue;
            if (!best || hit.distM < best.distM) best = hit;
          }
        }
      }
      return best;
    },
  };
}
