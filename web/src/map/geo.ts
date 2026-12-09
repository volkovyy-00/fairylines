import { toLngLat } from './coords';

import type { Position } from './geojson';
const R = 6371000;

/** Great-circle distance in metres. */
export function haversineM(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const φ1 = (lat1 * Math.PI) / 180;
  const φ2 = (lat2 * Math.PI) / 180;
  const Δφ = ((lat2 - lat1) * Math.PI) / 180;
  const Δλ = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(Δφ / 2) ** 2 + Math.cos(φ1) * Math.cos(φ2) * Math.sin(Δλ / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(a)));
}

/** Cumulative metres along a [lat, lon] polyline. */
export function lineLengthM(geom: [number, number][]): number {
  let d = 0;
  for (let i = 1; i < geom.length; i++) {
    d += haversineM(geom[i - 1][0], geom[i - 1][1], geom[i][0], geom[i][1]);
  }
  return d;
}

/** Point at distance `distM` along the polyline. */
export function pointAlong(geom: [number, number][], distM: number): [number, number] {
  if (geom.length === 0) return [0, 0];
  if (geom.length === 1 || distM <= 0) return [geom[0][0], geom[0][1]];
  let left = distM;
  for (let i = 1; i < geom.length; i++) {
    const seg = haversineM(geom[i - 1][0], geom[i - 1][1], geom[i][0], geom[i][1]);
    if (left <= seg || i === geom.length - 1) {
      const t = seg > 0 ? Math.min(1, left / seg) : 0;
      return [
        geom[i - 1][0] + (geom[i][0] - geom[i - 1][0]) * t,
        geom[i - 1][1] + (geom[i][1] - geom[i - 1][1]) * t,
      ];
    }
    left -= seg;
  }
  const last = geom[geom.length - 1];
  return [last[0], last[1]];
}

/** Nearest point on polyline to (lat, lon); returns [lat, lon]. */
export function nearestOnLine(
  lat: number,
  lon: number,
  geom: [number, number][],
): [number, number] {
  if (geom.length === 0) return [lat, lon];
  if (geom.length === 1) return [geom[0][0], geom[0][1]];
  let best = Infinity;
  let bestPt: [number, number] = [geom[0][0], geom[0][1]];
  for (let i = 1; i < geom.length; i++) {
    const a = geom[i - 1];
    const b = geom[i];
    // Project in local metres (equirectangular) for short segments.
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
      bestPt = [qLat, qLon];
    }
  }
  return bestPt;
}

export function geomToLineString(geom: [number, number][]): Position[] {
  return geom.map(([lat, lon]) => toLngLat(lat, lon));
}

/** Midpoint along polyline in lat/lon. */
export function midpoint(geom: [number, number][]): [number, number] {
  const len = lineLengthM(geom);
  return pointAlong(geom, len / 2);
}
