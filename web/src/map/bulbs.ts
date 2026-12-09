import { haversineM, nearestOnLine, pointAlong, lineLengthM } from './geo';
import type { FillerBulb, FullTopology, StopBulb, TopoEdge, TopoStop } from './types';
import { tokens } from './tokens';

const STOP_SPLIT_M = tokens.light.stopSplitM;
const STRING_GAP_M = tokens.light.stringGapM;

function minZoomForRank(rank: number): number {
  // presets.stopMinZoom: ["step",["get","rank"],12.6,3,12.1,4,11.5,5,0]
  if (rank >= 5) return 0;
  if (rank >= 4) return 11.5;
  if (rank >= 3) return 12.1;
  return 12.6;
}

function rankForPlatforms(platformIds: Set<string>, edges: TopoEdge[]): number {
  const lines = new Set<string>();
  for (const e of edges) {
    if (platformIds.has(e.from) || platformIds.has(e.to)) {
      for (const L of e.lines) lines.add(L);
    }
  }
  return lines.size;
}

function allGeomPoints(edges: TopoEdge[]): [number, number][][] {
  return edges.map((e) => e.geom).filter((g) => g.length > 0);
}

function snapToTracks(lat: number, lon: number, geoms: [number, number][][]): [number, number] {
  let best = Infinity;
  let bestPt: [number, number] = [lat, lon];
  for (const g of geoms) {
    const p = nearestOnLine(lat, lon, g);
    const d = haversineM(lat, lon, p[0], p[1]);
    if (d < best) {
      best = d;
      bestPt = p;
    }
  }
  return bestPt;
}

/**
 * Platforms sharing area_key are one stop. Taken in id order, a platform joins
 * the first bulb of its stop within STOP_SPLIT_M, else starts a new bulb.
 */
export function buildStopBulbs(topo: FullTopology): StopBulb[] {
  const byArea = new Map<string, TopoStop[]>();
  for (const s of topo.stops) {
    const list = byArea.get(s.area_key) ?? [];
    list.push(s);
    byArea.set(s.area_key, list);
  }
  const geoms = allGeomPoints(topo.edges);
  const bulbs: StopBulb[] = [];

  for (const [area_key, platforms] of byArea) {
    platforms.sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
    const groups: TopoStop[][] = [];
    for (const p of platforms) {
      let joined = false;
      for (const g of groups) {
        const meanLat = g.reduce((s, x) => s + x.lat, 0) / g.length;
        const meanLon = g.reduce((s, x) => s + x.lon, 0) / g.length;
        if (haversineM(p.lat, p.lon, meanLat, meanLon) <= STOP_SPLIT_M) {
          g.push(p);
          joined = true;
          break;
        }
      }
      if (!joined) groups.push([p]);
    }

    groups.forEach((g, idx) => {
      const meanLat = g.reduce((s, x) => s + x.lat, 0) / g.length;
      const meanLon = g.reduce((s, x) => s + x.lon, 0) / g.length;
      const [lat, lon] = snapToTracks(meanLat, meanLon, geoms);
      const allArea = new Set(platforms.map((x) => x.id));
      const rank = rankForPlatforms(allArea, topo.edges);
      bulbs.push({
        id: `${area_key}#${idx}`,
        area_key,
        name: g[0].name,
        stop_ids: g.map((x) => x.id),
        lat,
        lon,
        rank,
        minZoom: minZoomForRank(rank),
      });
    });
  }
  return bulbs;
}

/** Filler every STRING_GAP_M; skip within 0.7 gap of bulbs/fillers (shared track once). */
export function buildFillers(topo: FullTopology, bulbs: StopBulb[]): FillerBulb[] {
  const gap = STRING_GAP_M;
  const skipR = 0.7 * gap;
  const placed: { lat: number; lon: number }[] = bulbs.map((b) => ({
    lat: b.lat,
    lon: b.lon,
  }));
  const fillers: FillerBulb[] = [];
  let n = 0;

  const edges = [...topo.edges].sort((a, b) => lineLengthM(b.geom) - lineLengthM(a.geom));

  for (const e of edges) {
    if (e.geom.length < 2) continue;
    const len = lineLengthM(e.geom);
    if (len < gap) continue;
    for (let d = gap; d < len - gap * 0.25; d += gap) {
      const [lat, lon] = pointAlong(e.geom, d);
      let near = false;
      for (const p of placed) {
        if (haversineM(lat, lon, p.lat, p.lon) < skipR) {
          near = true;
          break;
        }
      }
      if (near) continue;
      placed.push({ lat, lon });
      fillers.push({ id: `f${n++}`, edge: e.id, lat, lon, i: n });
    }
  }
  return fillers;
}

/** Unique undirected wire segments for stringWire. */
export function uniqueWires(edges: TopoEdge[]): { id: string; geom: [number, number][] }[] {
  const seen = new Set<string>();
  const out: { id: string; geom: [number, number][] }[] = [];
  for (const e of edges) {
    if (e.geom.length < 2) continue;
    const a = e.geom[0];
    const b = e.geom[e.geom.length - 1];
    const k1 = `${a[0].toFixed(5)},${a[1].toFixed(5)}|${b[0].toFixed(5)},${b[1].toFixed(5)}`;
    const k2 = `${b[0].toFixed(5)},${b[1].toFixed(5)}|${a[0].toFixed(5)},${a[1].toFixed(5)}`;
    if (seen.has(k1) || seen.has(k2)) continue;
    seen.add(k1);
    out.push({ id: e.id, geom: e.geom });
  }
  return out;
}

export { STOP_SPLIT_M, STRING_GAP_M };
