/**
 * Route a tram's move between two GPS fixes along the tram-network wires.
 *
 * Gliding on the straight chord between fixes and re-snapping every frame
 * makes dots hop between streets at corners. Here the whole move is routed
 * once over the directed topology graph, and the dot then travels along
 * that polyline by distance.
 *
 * No route (terminus loop not in the topology, fix off-network, implausible
 * detour) → null; the caller glides the straight chord instead.
 */

import { haversineM } from './geo';
import type { GlidePath } from './glide';

/** A fix farther than this from every wire is not on the network. */
const LOCATE_M = 60;
/** Also try edges this much farther than the nearest (opposite-direction track). */
const LOCATE_SLACK_M = 14;
const MAX_CANDIDATES = 4;
/** A route may be this much longer than the chord (corners), plus a constant. */
const DETOUR_FACTOR = 1.8;
const DETOUR_PLUS_M = 60;
/** ~100 m cells at mid-latitudes. */
const CELL_DEG = 0.001;

export type RouterEdge = {
  id: string;
  from: string;
  to: string;
  geom: [number, number][];
};

export type TrackRouter = {
  /** Polyline from A to B along the wires, or null when there is no plausible one. */
  route(aLat: number, aLon: number, bLat: number, bLon: number): GlidePath | null;
};

type Edge = { from: string; to: string; geom: [number, number][]; cum: number[]; len: number };
type Hit = { e: number; s: number; dist: number };

function cellOf(lat: number, lon: number): [number, number] {
  return [Math.floor(lat / CELL_DEG), Math.floor(lon / CELL_DEG)];
}

/** Nearest point on segment AB to P: fraction along AB and distance in metres. */
function nearestOnSeg(
  lat: number,
  lon: number,
  a: [number, number],
  b: [number, number],
): { t: number; dist: number } {
  const mx = Math.cos((((a[0] + b[0]) / 2) * Math.PI) / 180);
  const dx = (b[1] - a[1]) * mx;
  const dy = b[0] - a[0];
  const len2 = dx * dx + dy * dy;
  const t =
    len2 > 0
      ? Math.max(0, Math.min(1, (((lon - a[1]) * mx) * dx + (lat - a[0]) * dy) / len2))
      : 0;
  const qLat = a[0] + (b[0] - a[0]) * t;
  const qLon = a[1] + (b[1] - a[1]) * t;
  return { t, dist: haversineM(lat, lon, qLat, qLon) };
}

/** Point at distance s along an edge. */
function pointAt(edge: Edge, s: number): [number, number] {
  const { geom, cum } = edge;
  if (s <= 0) return geom[0]!;
  if (s >= edge.len) return geom[geom.length - 1]!;
  let i = 1;
  while (i < cum.length - 1 && cum[i]! < s) i++;
  const span = cum[i]! - cum[i - 1]!;
  const t = span > 0 ? (s - cum[i - 1]!) / span : 0;
  const a = geom[i - 1]!;
  const b = geom[i]!;
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
}

/** Edge vertices strictly between distances s0 and s1, with both end points. */
function slice(edge: Edge, s0: number, s1: number, out: [number, number][]): void {
  out.push(pointAt(edge, s0));
  for (let i = 0; i < edge.geom.length; i++) {
    const c = edge.cum[i]!;
    if (c > s0 && c < s1) out.push(edge.geom[i]!);
  }
  out.push(pointAt(edge, s1));
}

export function toGlidePath(points: [number, number][]): GlidePath {
  const pts: [number, number][] = [];
  const cum: number[] = [];
  let len = 0;
  for (const p of points) {
    const last = pts[pts.length - 1];
    if (last) {
      const d = haversineM(last[0], last[1], p[0], p[1]);
      if (d < 0.01) continue;
      len += d;
    }
    pts.push(p);
    cum.push(len);
  }
  return { pts, cum, len };
}

export function buildTrackRouter(input: RouterEdge[]): TrackRouter {
  const edges: Edge[] = [];
  const byFrom = new Map<string, number[]>();
  const grid = new Map<string, { e: number; i: number }[]>();

  for (const raw of input) {
    if (raw.geom.length < 2) continue;
    const cum = [0];
    for (let i = 1; i < raw.geom.length; i++) {
      const a = raw.geom[i - 1]!;
      const b = raw.geom[i]!;
      cum.push(cum[i - 1]! + haversineM(a[0], a[1], b[0], b[1]));
    }
    const e = edges.length;
    edges.push({ from: raw.from, to: raw.to, geom: raw.geom, cum, len: cum[cum.length - 1]! });
    const list = byFrom.get(raw.from);
    if (list) list.push(e);
    else byFrom.set(raw.from, [e]);
    for (let i = 1; i < raw.geom.length; i++) {
      const [i0, j0] = cellOf(raw.geom[i - 1]![0], raw.geom[i - 1]![1]);
      const [i1, j1] = cellOf(raw.geom[i]![0], raw.geom[i]![1]);
      for (let ci = Math.min(i0, i1); ci <= Math.max(i0, i1); ci++) {
        for (let cj = Math.min(j0, j1); cj <= Math.max(j0, j1); cj++) {
          const k = `${ci}:${cj}`;
          const bucket = grid.get(k);
          if (bucket) bucket.push({ e, i });
          else grid.set(k, [{ e, i }]);
        }
      }
    }
  }

  /** Nearest point on each nearby edge, closest first. */
  function locate(lat: number, lon: number): Hit[] {
    const [ci, cj] = cellOf(lat, lon);
    const best = new Map<number, Hit>();
    for (let di = -1; di <= 1; di++) {
      for (let dj = -1; dj <= 1; dj++) {
        const bucket = grid.get(`${ci + di}:${cj + dj}`);
        if (!bucket) continue;
        for (const { e, i } of bucket) {
          const edge = edges[e]!;
          const hit = nearestOnSeg(lat, lon, edge.geom[i - 1]!, edge.geom[i]!);
          if (hit.dist > LOCATE_M) continue;
          const cur = best.get(e);
          if (cur && cur.dist <= hit.dist) continue;
          const s = edge.cum[i - 1]! + (edge.cum[i]! - edge.cum[i - 1]!) * hit.t;
          best.set(e, { e, s, dist: hit.dist });
        }
      }
    }
    const hits = [...best.values()].sort((x, y) => x.dist - y.dist);
    if (hits.length === 0) return hits;
    const cut = hits[0]!.dist + LOCATE_SLACK_M;
    return hits.filter((h) => h.dist <= cut).slice(0, MAX_CANDIDATES);
  }

  /** Shortest chain of whole edges from the end of `a` to the start of `b`. */
  function chain(a: Hit, b: Hit, limit: number): { len: number; mids: number[] } | null {
    if (a.e === b.e && b.s >= a.s - 1) return { len: Math.max(0, b.s - a.s), mids: [] };
    type Node = { e: number; cost: number; mids: number[] };
    const open: Node[] = [{ e: a.e, cost: edges[a.e]!.len - a.s, mids: [] }];
    const seen = new Map<number, number>();
    let found: { len: number; mids: number[] } | null = null;
    while (open.length > 0) {
      let k = 0;
      for (let i = 1; i < open.length; i++) if (open[i]!.cost < open[k]!.cost) k = i;
      const node = open.splice(k, 1)[0]!;
      if (found && node.cost >= found.len) break;
      for (const nx of byFrom.get(edges[node.e]!.to) ?? []) {
        if (nx === b.e) {
          const total = node.cost + b.s;
          if (total <= limit && (!found || total < found.len)) {
            found = { len: total, mids: node.mids };
          }
          continue;
        }
        const cost = node.cost + edges[nx]!.len;
        if (cost > limit) continue;
        const prev = seen.get(nx);
        if (prev != null && prev <= cost) continue;
        seen.set(nx, cost);
        open.push({ e: nx, cost, mids: [...node.mids, nx] });
      }
    }
    return found;
  }

  return {
    route(aLat, aLon, bLat, bLon) {
      const from = locate(aLat, aLon);
      const to = locate(bLat, bLon);
      if (from.length === 0 || to.length === 0) return null;
      const chord = haversineM(aLat, aLon, bLat, bLon);
      const limit = chord * DETOUR_FACTOR + DETOUR_PLUS_M;
      let best: { a: Hit; b: Hit; len: number; mids: number[]; score: number } | null = null;
      for (const a of from) {
        for (const b of to) {
          const c = chain(a, b, limit);
          if (!c) continue;
          // Prefer short routes; break ties towards the wires nearest the fixes.
          const score = c.len + a.dist + b.dist;
          if (!best || score < best.score) best = { a, b, ...c, score };
        }
      }
      if (!best) return null;
      const pts: [number, number][] = [[aLat, aLon]];
      const ea = edges[best.a.e]!;
      const eb = edges[best.b.e]!;
      if (best.a.e === best.b.e && best.mids.length === 0 && best.b.s >= best.a.s - 1) {
        slice(ea, best.a.s, Math.max(best.a.s, best.b.s), pts);
      } else {
        slice(ea, best.a.s, ea.len, pts);
        for (const m of best.mids) for (const p of edges[m]!.geom) pts.push(p);
        slice(eb, 0, best.b.s, pts);
      }
      pts.push([bLat, bLon]);
      return toGlidePath(pts);
    },
  };
}
