/**
 * Bridge 7.9 vehicle-state + launch framing onto MapApi (contracts/design/map-api.ts).
 * Map implementation owned by 7.8; we only call the interface.
 */

import { isHiddenJam, isOpenJam, shortLine } from './format';
import type {
  Bounds,
  MapApi,
  MapJam,
  MapVehicle,
  Padding,
  SnowdriftInput,
  VehicleFrame,
} from './mapTypes';
import type { Forecast, JamFile, LiveFile, LiveIncidents, LiveJam } from './types';
import { isTram, judgeVehicle, stalledMemberIds, type PrevFix } from './vehicleState';

export const SHEET_STATUS_TOP = 42; // 16 + 26 badge
/** Phone sheet width; desktop docks it as a right column (tokens --sheet-w). */
export const SHEET_WIDTH_PX = 390;
export const DESKTOP_SHEET_MQ = '(min-width: 900px)';

export function isDesktopSheet(): boolean {
  return typeof window !== 'undefined' && window.matchMedia(DESKTOP_SHEET_MQ).matches;
}

/** fitBounds padding: bottom sheet on phone; right column on wide screens. */
export function sheetPadding(sheetPx: number, desktop = isDesktopSheet()): Padding {
  if (desktop) {
    return {
      top: SHEET_STATUS_TOP + 24,
      right: SHEET_WIDTH_PX + 24,
      bottom: 24,
      left: 24,
    };
  }
  return {
    top: SHEET_STATUS_TOP + 24,
    right: 24,
    bottom: sheetPx + 24,
    left: 24,
  };
}

/** LIVE map/sheet: open detector jams only (never CLEARED / depot self-loops). */
export function liveOpenJams(jams: LiveJam[]): LiveJam[] {
  return jams.filter((j) => isOpenJam(j.state) && !isHiddenJam(j));
}

export function liveToMapJams(jams: LiveJam[]): MapJam[] {
  // Defense in depth: never emit CLEARED bulbs even if a caller forgets to filter.
  return liveOpenJams(jams).map((j) => ({
    jam_id: j.jam_id,
    edge: j.edge,
    severity: j.severity,
    lat: j.lat,
    lon: j.lon,
    area_name: j.area_name,
    member_ids: j.members,
    state: j.state === 'CLEARING' ? ('clearing' as const) : ('open' as const),
  }));
}

/** Replay/featured jam: always passed 'open' while selected so red stretch draws. */
export function jamFileToMapJam(file: JamFile): MapJam {
  const last = file.observed.at(-1);
  return {
    jam_id: file.jam_id,
    edge: file.jam_key,
    severity: file.severity.level,
    lat: file.lat,
    lon: file.lon,
    area_name: file.area?.name ?? file.from_name,
    member_ids: last?.vehicles ?? [],
    state: 'open',
  };
}

export function forecastToSnowdrift(forecast: Forecast, jamKey: string): SnowdriftInput {
  const step30 = forecast.frames.find((f) => f.plus_min === 30) ?? forecast.frames.at(-1)!;
  const labels = forecast.frames
    .filter((f) => f.plus_min === 10 || f.plus_min === 20 || f.plus_min === 30)
    .map((f) => ({
      plus_min: f.plus_min,
      held: f.held,
      edge: f.edges[0] ?? jamKey,
    }));
  return {
    source: 'forecast',
    blocked_edges: [jamKey],
    step: {
      plus_min: step30.plus_min,
      edges: step30.edges.map((edge) => ({
        edge,
        held: null,
        plus_min: step30.plus_min,
      })),
      held: step30.held,
      lines: step30.lines,
    },
    labels,
  };
}

const prevFixes = new Map<string, PrevFix>();

export type LiveMotionRow = MapVehicle & { fix_ts: number };

/** Judge LIVE/REPLAY trams once; LIVE glide + buildVehicleFrame both use this. */
export function judgeLiveTrams(
  live: LiveFile,
  incidents: LiveIncidents | null,
  dataMode: 'LIVE' | 'REPLAY',
): { vehicles: LiveMotionRow[]; flags: VehicleFrame['flags'] } {
  const stalled = incidents ? stalledMemberIds(incidents.jams) : new Set<string>();
  const noSignal = new Set(incidents?.no_signal ?? []);
  const nowEpoch =
    dataMode === 'LIVE'
      ? Math.floor(Date.now() / 1000)
      : Math.floor(new Date(live.ts).getTime() / 1000);

  const vehicles: LiveMotionRow[] = [];
  for (const v of live.v) {
    if (!isTram(v.vehicle_id)) continue;
    const prev = prevFixes.get(v.vehicle_id);
    const state = judgeVehicle(v, prev, nowEpoch, stalled, dataMode, noSignal);
    prevFixes.set(v.vehicle_id, {
      lat: v.lat,
      lon: v.lon,
      fix_ts: v.fix_ts,
      state,
    });
    vehicles.push({
      vehicle_id: v.vehicle_id,
      line: shortLine(v.route_id),
      lat: v.lat,
      lon: v.lon,
      bearing: dataMode === 'REPLAY' ? null : v.bearing,
      state,
      fix_ts: v.fix_ts,
    });
  }

  const flags =
    dataMode === 'LIVE' && incidents
      ? incidents.tram_flags.map((f) => ({
          vehicle_id: f.vehicle_id,
          line: f.line,
          kind: 'lone_tram' as const,
        }))
      : [];

  return { vehicles, flags };
}

export function buildVehicleFrame(
  live: LiveFile,
  incidents: LiveIncidents | null,
  dataMode: 'LIVE' | 'REPLAY',
): VehicleFrame {
  const { vehicles, flags } = judgeLiveTrams(live, incidents, dataMode);
  // Keep fix_ts on the runtime object (createMap reads it for per-tram glide).
  return {
    mode: dataMode,
    ts: live.ts,
    vehicles: vehicles as unknown as MapVehicle[],
    flags,
  };
}

export function openJamBounds(jams: LiveJam[]): Bounds | null {
  const open = liveOpenJams(jams);
  if (open.length === 0) return null;
  let minLat = Infinity;
  let maxLat = -Infinity;
  let minLon = Infinity;
  let maxLon = -Infinity;
  for (const j of open) {
    minLat = Math.min(minLat, j.lat);
    maxLat = Math.max(maxLat, j.lat);
    minLon = Math.min(minLon, j.lon);
    maxLon = Math.max(maxLon, j.lon);
  }
  // pad slightly so a single point still has a box
  if (minLat === maxLat) {
    minLat -= 0.002;
    maxLat += 0.002;
  }
  if (minLon === maxLon) {
    minLon -= 0.003;
    maxLon += 0.003;
  }
  return { sw: { lat: minLat, lon: minLon }, ne: { lat: maxLat, lon: maxLon } };
}

export function meanStop(
  topology: NonNullable<ReturnType<MapApi['topology']>>,
  name: string,
): { lat: number; lon: number } | null {
  const stops = topology.stops.filter((s) => s.name === name);
  if (stops.length === 0) return null;
  const lat = stops.reduce((a, s) => a + s.lat, 0) / stops.length;
  const lon = stops.reduce((a, s) => a + s.lon, 0) / stops.length;
  return { lat, lon };
}

export function applyLaunchFrame(
  map: MapApi,
  incidents: LiveIncidents,
  sheetPx: number,
  demoStop: string,
  featuredAreaName: string | null,
): void {
  const pad = sheetPadding(sheetPx);
  const bounds = openJamBounds(incidents.jams);
  if (bounds) {
    map.fitBounds(bounds, pad, 13);
    return;
  }
  const topo = map.topology();
  if (!topo) return;
  const name = featuredAreaName ?? demoStop;
  const c = meanStop(topo, name);
  if (c) map.flyTo(c, 13);
}
