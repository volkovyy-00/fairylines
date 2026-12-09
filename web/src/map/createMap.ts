import {
  Map as MlMap,
  addProtocol,
  setWorkerUrl,
  GPUInitializationError,
} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import { Protocol } from 'pmtiles';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import type {
  BlockTarget,
  BlownBulbMark,
  Bounds,
  DataMode,
  LatLon,
  MapApi,
  MapEvents,
  MapJam,
  MapMode,
  Padding,
  Selection,
  SnowdriftInput,
  Topology,
  VehicleFrame,
  VehicleState,
} from './api-types';
import { toLngLat } from './coords';
import { geomToLineString, haversineM, midpoint } from './geo';

/** LIVE: sparse GPS can jump farther between own fixes; REPLAY stays tight. */
const TRAM_JUMP_LIVE_M = 1000;
const TRAM_JUMP_REPLAY_M = 300;
/** Glide duration from a tram's own fix_ts delta, clamped. */
const SLIDE_MIN_MS = 10_000;
const SLIDE_MAX_MS = 60_000;
/** Ignore fps degradation during map warm-up. */
const FPS_GRACE_MS = 5_000;
/** Re-enable jam pulse after this many consecutive good seconds. */
const FPS_RECOVER_S = 3;
/** Cap tram GeoJSON setData rate (DESIGN §10 bar is 30 fps). */
const TRAM_PAINT_MIN_MS = 1000 / 30;
import { buildFillers, buildStopBulbs } from './bulbs';
import {
  SRC,
  addFairySourcesAndLayers,
  fillersFC,
  setSourceData,
  stopsFC,
  wiresFC,
} from './layers';
import {
  buildUpstreamFromStop,
  buildUpstreamGeom,
  queueStuckLabel,
  shortBlockBar,
  spacedAlong,
} from './queueDraw';
import { snapTramsEnabled } from './snapFlag';
import { SNAP_HIDE_M, buildTrackSnapIndex, type TrackSnapIndex } from './snapIndex';
import { buildBasemapStyle, paint } from './style';
import { tokens } from './tokens';
import type { FillerBulb, FullTopology, StopBulb, TopoEdge } from './types';
import { toPublicTopology } from './types';
import presets from './presets';

import type { Feature, FeatureCollection } from './geojson';

const emptyFc = (): FeatureCollection => ({ type: 'FeatureCollection', features: [] });

let workerReady = false;
let protocolReady = false;

function ensureMapLibreOnce(): void {
  if (!workerReady) {
    setWorkerUrl(workerUrl);
    workerReady = true;
  }
  if (!protocolReady) {
    const p = new Protocol();
    addProtocol('pmtiles', p.tile);
    protocolReady = true;
  }
}

type ListenerMap = {
  [K in keyof MapEvents]: Set<(payload: MapEvents[K]) => void>;
};

type QueuedCall = () => void;

type SlideState = {
  id: string;
  line: string;
  fromLat: number;
  fromLon: number;
  toLat: number;
  toLon: number;
  bearing: number | null;
  state: VehicleState;
  t0: number;
  dur: number;
  /** Last GPS fix_ts (epoch s) this slide targets; unchanged → do not restart. */
  fixTs: number | null;
};

const TAP_STOP = (presets as { tapStopPx?: number }).tapStopPx ?? 20;
const TAP_CABLE = (presets as { tapCablePx?: number }).tapCablePx ?? 10;
const FIT_MS = 700;
/** WHAT-IF freeze: keep trams readable, clearly dimmed vs live sparks. */
const TRAM_DIM = 0.4;

const TRAM_OPACITY_LAYERS: { id: string; preset: string; prop: string }[] = [
  { id: 'fl-tram-halo', preset: 'tramHalo', prop: 'circle-opacity' },
  { id: 'fl-tram', preset: 'tram', prop: 'circle-opacity' },
  { id: 'fl-tram-standing', preset: 'vehicleStanding', prop: 'circle-opacity' },
  { id: 'fl-tram-nosignal', preset: 'vehicleNoSignal', prop: 'circle-opacity' },
  { id: 'fl-stalled-halo', preset: 'vehicleStalledHalo', prop: 'circle-opacity' },
  { id: 'fl-stalled', preset: 'vehicleStalled', prop: 'circle-opacity' },
  { id: 'fl-tram-flag', preset: 'tramFlag', prop: 'circle-opacity' },
];

export function createMap(
  container: HTMLElement,
  opts: { mode: MapMode; pixelRatioCap?: number },
): MapApi {
  ensureMapLibreOnce();

  const listeners: ListenerMap = {
    ready: new Set(),
    unavailable: new Set(),
    'tap-stop': new Set(),
    'tap-edge': new Set(),
    'tap-jam': new Set(),
    'tap-empty': new Set(),
    degraded: new Set(),
  };

  const emit = <K extends keyof MapEvents>(event: K, payload: MapEvents[K]) => {
    for (const cb of listeners[event]) cb(payload);
  };

  let destroyed = false;
  let ready = false;
  let map: MlMap | null = null;
  let labelsAdded = false;
  let publicTopo: Topology | null = null;
  let bulbs: StopBulb[] = [];
  let fillers: FillerBulb[] = [];
  let edgeById = new Map<string, TopoEdge>();
  /** Snap GPS fixes onto tram wires; null until topology loads. */
  let trackSnap: TrackSnapIndex | null = null;
  let dataMode: DataMode = 'LIVE';
  let reducedMotion = false;
  let paused = false;
  let pulseOff = false;
  let jamPulseRaf = 0;
  let blownPulseRaf = 0;
  let slideRaf = 0;
  let fpsRaf = 0;
  let slides = new Map<string, SlideState>();
  let readyAt = 0;
  let fpsGoodStreak = 0;
  let lastTramPaint = 0;
  let lastJams: MapJam[] = [];
  let lastBlown: BlownBulbMark[] = [];
  let lastBlownPts: { jam_id: string; lat: number; lon: number; featured: boolean }[] = [];
  let lastSnow: SnowdriftInput | null = null;
  let lastBlock: BlockTarget | null = null;
  let lastSel: Selection = null;
  let queue: QueuedCall[] = [];
  let networkBounds: Bounds | null = null;

  const cap = opts.pixelRatioCap ?? tokens.phone.pixelRatioCap;
  const pixelRatio = Math.min(
    typeof devicePixelRatio === 'number' ? devicePixelRatio : 1,
    cap,
  );

  const runOrQueue = (fn: QueuedCall) => {
    if (destroyed) return;
    if (ready && map) fn();
    else queue.push(fn);
  };

  const flushQueue = () => {
    const q = queue;
    queue = [];
    for (const fn of q) fn();
  };

  const origin = typeof location !== 'undefined' ? location.origin : '';

  try {
    const { style, labelLayers } = buildBasemapStyle(origin, opts.mode);
    map = new MlMap({
      container,
      style: style as never,
      center: [14.4378, 50.0755],
      zoom: 12,
      attributionControl: { compact: true },
      pixelRatio,
      maxPitch: 0,
      pitchWithRotate: false,
      dragRotate: false,
      rollEnabled: false,
    });

    map.on('load', () => {
      if (!map || destroyed) return;
      addFairySourcesAndLayers(map);
      // Labels after first paint so glyphs load lazily.
      requestAnimationFrame(() => {
        if (!map || destroyed || labelsAdded) return;
        for (const layer of labelLayers) {
          if (!map.getLayer(layer.id)) map.addLayer(layer as never);
        }
        labelsAdded = true;
      });
      void fetchTopology();
    });

    map.on('click', (e) => {
      if (!ready || !map) return;
      handleTap(e.point.x, e.point.y, e.lngLat.lat, e.lngLat.lng);
    });

    map.on('zoom', () => {
      if (!ready || !map) return;
      setSourceData(map, SRC.stops, stopsFC(bulbs, map.getZoom()));
    });

    const onVis = () => {
      if (document.visibilityState === 'hidden') pauseInternal();
      else if (!paused) resumeInternal();
    };
    document.addEventListener('visibilitychange', onVis);

    const destroyVis = () => document.removeEventListener('visibilitychange', onVis);

    async function fetchTopology(): Promise<void> {
      while (!destroyed) {
        try {
          const res = await fetch('/api/topology');
          if (res.status === 503) {
            await sleep(2000);
            continue;
          }
          if (!res.ok) {
            await sleep(2000);
            continue;
          }
          const body = (await res.json()) as FullTopology;
          applyTopology(body);
          return;
        } catch {
          await sleep(2000);
        }
      }
    }

    function applyTopology(body: FullTopology): void {
      if (!map || destroyed) return;
      publicTopo = toPublicTopology(body);
      edgeById = new Map(body.edges.map((e) => [e.id, e]));
      trackSnap = buildTrackSnapIndex(
        body.edges.map((e) => e.geom).filter((g) => g.length >= 2),
      );
      bulbs = buildStopBulbs(body);
      fillers = buildFillers(body, bulbs);
      setSourceData(map, SRC.wires, wiresFC(body.edges));
      setSourceData(map, SRC.fillers, fillersFC(fillers));
      setSourceData(map, SRC.stops, stopsFC(bulbs, map.getZoom()));

      let minLat = Infinity,
        minLon = Infinity,
        maxLat = -Infinity,
        maxLon = -Infinity;
      for (const e of body.edges) {
        for (const [la, lo] of e.geom) {
          if (la < minLat) minLat = la;
          if (lo < minLon) minLon = lo;
          if (la > maxLat) maxLat = la;
          if (lo > maxLon) maxLon = lo;
        }
      }
      if (Number.isFinite(minLat)) {
        networkBounds = {
          sw: { lat: minLat, lon: minLon },
          ne: { lat: maxLat, lon: maxLon },
        };
      }

      ready = true;
      readyAt = performance.now();
      fpsGoodStreak = 0;
      flushQueue();
      emit('ready', undefined);
      startFpsWatch();
      if (!reducedMotion && !pulseOff) startJamPulse();
    }

    function handleTap(px: number, py: number, lat: number, lon: number): void {
      if (!map) return;
      // (1) stop bulb within 20 px
      const stopHit = map.queryRenderedFeatures([px, py], {
        layers: ['fl-stop-bulb', 'fl-stop-halo', 'fl-filler-stop'],
      });
      for (const f of stopHit) {
        const area_key = f.properties?.area_key as string | undefined;
        const stop_id = f.properties?.stop_id as string | undefined;
        if (area_key && stop_id) {
          emit('tap-stop', { stop_id, area_key });
          return;
        }
      }
      // Also check distance to bulbs for 20px
      for (const b of bulbs) {
        const p = map.project(toLngLat(b.lat, b.lon));
        if (Math.hypot(p.x - px, p.y - py) <= TAP_STOP) {
          emit('tap-stop', { stop_id: b.stop_ids[0], area_key: b.area_key });
          return;
        }
      }

      // (2) stuck tram or jammed stretch within 20 px
      const jamPt = map.queryRenderedFeatures([px, py], {
        layers: ['fl-stalled', 'fl-stalled-halo', 'fl-jam-wire', 'fl-jam-glow', 'fl-jam-bulb'],
      });
      for (const f of jamPt) {
        const jam_id = f.properties?.jam_id as string | undefined;
        if (jam_id) {
          emit('tap-jam', { jam_id });
          return;
        }
      }
      for (const j of lastJams) {
        if (j.state === 'cleared') continue;
        const p = map.project(toLngLat(j.lat, j.lon));
        if (Math.hypot(p.x - px, p.y - py) <= TAP_STOP) {
          emit('tap-jam', { jam_id: j.jam_id });
          return;
        }
        const edge = edgeById.get(j.edge);
        if (edge) {
          for (const [la, lo] of edge.geom) {
            const q = map.project(toLngLat(la, lo));
            if (Math.hypot(q.x - px, q.y - py) <= TAP_STOP) {
              emit('tap-jam', { jam_id: j.jam_id });
              return;
            }
          }
        }
      }

      // (2b) LIVE blown history bulbs within 20 px → open that jam's replay
      const blownHit = map.queryRenderedFeatures([px, py], {
        layers: ['fl-blown-bulb', 'fl-blown-halo', 'fl-blown-label'],
      });
      for (const f of blownHit) {
        const jam_id = f.properties?.jam_id as string | undefined;
        if (jam_id) {
          emit('tap-jam', { jam_id });
          return;
        }
      }
      for (const b of lastBlownPts) {
        const p = map.project(toLngLat(b.lat, b.lon));
        if (Math.hypot(p.x - px, p.y - py) <= TAP_STOP) {
          emit('tap-jam', { jam_id: b.jam_id });
          return;
        }
      }

      // (3) bare wire within 10 px
      const wireHit = map.queryRenderedFeatures(
        [
          [px - TAP_CABLE, py - TAP_CABLE],
          [px + TAP_CABLE, py + TAP_CABLE],
        ],
        { layers: ['fl-string-wire'] },
      );
      for (const f of wireHit) {
        const edge = f.properties?.id as string | undefined;
        if (edge) {
          emit('tap-edge', { edge });
          return;
        }
      }
      // nearest edge by screen distance
      let best = Infinity;
      let bestEdge: string | null = null;
      for (const e of edgeById.values()) {
        for (const [la, lo] of e.geom) {
          const q = map.project(toLngLat(la, lo));
          const d = Math.hypot(q.x - px, q.y - py);
          if (d < best) {
            best = d;
            bestEdge = e.id;
          }
        }
      }
      if (bestEdge && best <= TAP_CABLE) {
        emit('tap-edge', { edge: bestEdge });
        return;
      }

      void lat;
      void lon;
      emit('tap-empty', undefined);
    }

    // keep destroyVis on the api via closure
    (container as HTMLElement & { __flDestroyVis?: () => void }).__flDestroyVis = destroyVis;
  } catch (err) {
    const reason =
      err instanceof GPUInitializationError || (err as { name?: string })?.name === 'GPUInitializationError'
        ? 'webgl'
        : String((err as Error)?.message ?? err);
    queueMicrotask(() => emit('unavailable', { reason }));
  }

  function sleep(ms: number): Promise<void> {
    return new Promise((r) => setTimeout(r, ms));
  }

  /** Snap onto tram wires; null → hide (depot/garage > SNAP_HIDE_M). */
  function snapVehicle(lat: number, lon: number): { lat: number; lon: number } | null {
    // Kill switch: ?snap=0 or SNAP_TRAMS_DEFAULT=false → pass GPS through.
    if (!snapTramsEnabled()) return { lat, lon };
    // Topology not ready yet — show raw GPS until wires load (then next frame snaps).
    if (!trackSnap) return { lat, lon };
    const hit = trackSnap.snap(lat, lon, SNAP_HIDE_M);
    return hit ? { lat: hit.lat, lon: hit.lon } : null;
  }

  function setVehicles(frame: VehicleFrame, o: { slideMs: number }): void {
    runOrQueue(() => {
      if (!map) return;
      // Honour the frame's mode so REPLAY dots never sit behind a stale LIVE flag filter.
      const modeChanged = dataMode !== frame.mode;
      dataMode = frame.mode;
      const now = performance.now();
      // REPLAY look-ahead (slideMs≤0) + mode switch + reduced-motion: place instantly.
      // LIVE keeps gliding even if the caller passes a hint; per-tram fix_ts owns duration.
      const replayInstant = frame.mode === 'REPLAY' && o.slideMs <= 0;
      const forceInstant = modeChanged || reducedMotion || replayInstant;
      const jumpM = frame.mode === 'LIVE' ? TRAM_JUMP_LIVE_M : TRAM_JUMP_REPLAY_M;
      const next = new Map<string, SlideState>();
      const stalledIds = new Set(
        lastJams.filter((j) => j.state !== 'cleared').flatMap((j) => j.member_ids),
      );
      let anyGlide = false;

      for (const v of frame.vehicles) {
        const snapped = snapVehicle(v.lat, v.lon);
        // Off-network (depot/garage): drop the dot entirely.
        if (!snapped) continue;

        let state = v.state;
        if (stalledIds.has(v.vehicle_id)) state = 'STALLED';
        // Replay has no bearing and no standing heuristic — always draw as MOVING dots.
        if (frame.mode === 'REPLAY' && state !== 'STALLED') state = 'MOVING';

        const fixRaw = (v as unknown as { fix_ts?: unknown }).fix_ts;
        const fixTs =
          typeof fixRaw === 'number' && Number.isFinite(fixRaw) ? fixRaw : null;

        const prev = slides.get(v.vehicle_id);

        // Same GPS fix as last poll → keep this tram's glide; do not restart.
        if (
          prev &&
          !forceInstant &&
          ((fixTs != null && prev.fixTs === fixTs) ||
            (fixTs == null &&
              prev.toLat === snapped.lat &&
              prev.toLon === snapped.lon))
        ) {
          next.set(v.vehicle_id, {
            ...prev,
            line: v.line,
            bearing: frame.mode === 'REPLAY' ? null : v.bearing,
            state,
          });
          if (prev.dur > 0 && now - prev.t0 < prev.dur) anyGlide = true;
          continue;
        }

        const fromLat = prev ? interp(prev).lat : snapped.lat;
        const fromLon = prev ? interp(prev).lon : snapped.lon;
        const movedM = prev
          ? haversineM(fromLat, fromLon, snapped.lat, snapped.lon)
          : 0;
        const jump = !prev || forceInstant || movedM > jumpM;

        let dur = 0;
        if (!jump) {
          if (
            frame.mode === 'LIVE' &&
            fixTs != null &&
            prev?.fixTs != null &&
            fixTs > prev.fixTs
          ) {
            dur = Math.min(
              SLIDE_MAX_MS,
              Math.max(SLIDE_MIN_MS, (fixTs - prev.fixTs) * 1000),
            );
          } else if (frame.mode === 'LIVE') {
            // First fix for this tram / missing fix_ts: fall back to caller hint.
            const hint = Math.max(0, o.slideMs);
            dur =
              hint > 0
                ? Math.min(SLIDE_MAX_MS, Math.max(SLIDE_MIN_MS, hint))
                : SLIDE_MIN_MS;
          } else {
            dur = Math.max(0, o.slideMs);
          }
        }

        if (dur > 0) anyGlide = true;
        next.set(v.vehicle_id, {
          id: v.vehicle_id,
          line: v.line,
          fromLat: jump ? snapped.lat : fromLat,
          fromLon: jump ? snapped.lon : fromLon,
          toLat: snapped.lat,
          toLon: snapped.lon,
          bearing: frame.mode === 'REPLAY' ? null : v.bearing,
          state,
          t0: now,
          dur,
          fixTs,
        });
      }
      slides = next;

      // flags: live only — same snapped coords as the tram (skip if hidden).
      const flagFc: FeatureCollection = {
        type: 'FeatureCollection',
        features:
          dataMode === 'LIVE'
            ? frame.flags.flatMap((f) => {
                const s = slides.get(f.vehicle_id);
                if (!s) return [];
                return [
                  {
                    type: 'Feature' as const,
                    id: f.vehicle_id,
                    properties: { id: f.vehicle_id, line: f.line },
                    geometry: {
                      type: 'Point' as const,
                      coordinates: toLngLat(s.toLat, s.toLon),
                    },
                  },
                ];
              })
            : [],
      };
      setSourceData(map, SRC.flags, flagFc);
      paintVehicles(true);
      // RAF glide while any tram is mid-slide. REPLAY look-ahead is slideMs 0.
      if (!paused && anyGlide) startSlideLoop();
    });
  }

  function interp(s: SlideState): { lat: number; lon: number } {
    if (s.dur <= 0) return { lat: s.toLat, lon: s.toLon };
    const t = Math.min(1, (performance.now() - s.t0) / s.dur);
    return {
      lat: s.fromLat + (s.toLat - s.fromLat) * t,
      lon: s.fromLon + (s.toLon - s.fromLon) * t,
    };
  }

  function paintVehicles(force = false): void {
    if (!map) return;
    const now = performance.now();
    // Cap GeoJSON churn at ~30 fps; force on new setVehicles.
    if (!force && now - lastTramPaint < TRAM_PAINT_MIN_MS) return;
    lastTramPaint = now;
    const moving: Feature[] = [];
    const stalled: Feature[] = [];
    for (const s of slides.values()) {
      const raw = interp(s);
      // Re-snap every paint so LIVE mid-glide chords stay on the wire.
      const snapped = snapVehicle(raw.lat, raw.lon);
      if (!snapped) continue;
      const feat: Feature = {
        type: 'Feature',
        id: s.id,
        properties: { id: s.id, line: s.line, state: s.state, k: 0 },
        geometry: { type: 'Point', coordinates: toLngLat(snapped.lat, snapped.lon) },
      };
      if (s.state === 'STALLED') stalled.push(feat);
      else moving.push(feat);
    }
    setSourceData(map, SRC.trams, { type: 'FeatureCollection', features: moving });
    setSourceData(map, SRC.stalled, { type: 'FeatureCollection', features: stalled });
  }

  /** Per-frame interpolate by vehicle_id until every slide reaches its next fix. */
  function startSlideLoop(): void {
    cancelAnimationFrame(slideRaf);
    const tick = () => {
      if (destroyed || paused || !map) {
        slideRaf = 0;
        return;
      }
      paintVehicles(false);
      const now = performance.now();
      let any = false;
      for (const s of slides.values()) {
        if (s.dur > 0 && now - s.t0 < s.dur) {
          any = true;
          break;
        }
      }
      // Keep RAF only while gliding — ~350 trams stay smooth on phone.
      if (any) slideRaf = requestAnimationFrame(tick);
      else slideRaf = 0;
    };
    slideRaf = requestAnimationFrame(tick);
  }

  function setBlownBulbs(marks: BlownBulbMark[]): void {
    runOrQueue(() => {
      if (!map) return;
      lastBlown = marks;
      const feats: Feature[] = [];
      const pts: { jam_id: string; lat: number; lon: number; featured: boolean }[] = [];
      for (const m of marks) {
        const edge = edgeById.get(m.edge);
        let lat: number | null = null;
        let lon: number | null = null;
        if (edge && edge.geom.length >= 1) {
          [lat, lon] = midpoint(edge.geom);
        } else if (
          typeof m.lat === 'number' &&
          typeof m.lon === 'number' &&
          Number.isFinite(m.lat) &&
          Number.isFinite(m.lon)
        ) {
          lat = m.lat;
          lon = m.lon;
        } else {
          continue;
        }
        const featured = m.featured ? 1 : 0;
        feats.push({
          type: 'Feature',
          id: `blown:${m.edge}`,
          properties: {
            id: `blown:${m.edge}`,
            jam_id: m.jam_id,
            edge: m.edge,
            count: Math.max(1, Math.round(m.count)),
            featured,
            label: m.label ?? '',
            kind: 'blown',
          },
          geometry: { type: 'Point', coordinates: toLngLat(lat, lon) },
        });
        pts.push({ jam_id: m.jam_id, lat, lon, featured: Boolean(m.featured) });
      }
      lastBlownPts = pts;
      setSourceData(map, SRC.blownBulbs, { type: 'FeatureCollection', features: feats });
      if (pts.some((p) => p.featured) && !reducedMotion && !pulseOff) {
        startBlownPulse();
      } else {
        cancelAnimationFrame(blownPulseRaf);
        setBlownFeaturedOpacity(1);
      }
    });
  }

  function setJams(jams: MapJam[]): void {
    runOrQueue(() => {
      if (!map) return;
      lastJams = jams;
      const lineFeats: Feature[] = [];
      const bulbFeats: Feature[] = [];
      for (const j of jams) {
        if (j.state === 'cleared') continue;
        // Clearing jams fade out (showcase); open/clearing still draw.
        const fade = j.state === 'clearing' ? 1 : 0;
        const edge = edgeById.get(j.edge);
        if (edge && edge.geom.length >= 2) {
          lineFeats.push({
            type: 'Feature',
            id: j.jam_id,
            properties: {
              id: j.jam_id,
              jam_id: j.jam_id,
              kind: 'jam',
              edge: j.edge,
              fade,
            },
            geometry: { type: 'LineString', coordinates: geomToLineString(edge.geom) },
          });
          // jam bulbs: stops + fillers on this edge
          for (const b of bulbs) {
            if (b.stop_ids.includes(edge.from) || b.stop_ids.includes(edge.to)) {
              bulbFeats.push({
                type: 'Feature',
                id: `${j.jam_id}:${b.id}`,
                properties: {
                  id: `${j.jam_id}:${b.id}`,
                  jam_id: j.jam_id,
                  kind: 'jam',
                  stop: 1,
                  out: 0,
                  fade,
                },
                geometry: { type: 'Point', coordinates: toLngLat(b.lat, b.lon) },
              });
            }
          }
          let fi = 0;
          for (const f of fillers) {
            if (f.edge !== j.edge) continue;
            const out = fi % 4 === 3 ? 1 : 0;
            fi++;
            bulbFeats.push({
              type: 'Feature',
              id: `${j.jam_id}:${f.id}`,
              properties: {
                id: `${j.jam_id}:${f.id}`,
                jam_id: j.jam_id,
                kind: 'jam',
                stop: 0,
                out,
                fade,
              },
              geometry: { type: 'Point', coordinates: toLngLat(f.lat, f.lon) },
            });
          }
        } else {
          // edge missing: mark at jam lat/lon only
          bulbFeats.push({
            type: 'Feature',
            id: j.jam_id,
            properties: {
              id: j.jam_id,
              jam_id: j.jam_id,
              kind: 'jam',
              stop: 1,
              out: 0,
              fade,
              area_name: j.area_name,
            },
            geometry: { type: 'Point', coordinates: toLngLat(j.lat, j.lon) },
          });
        }
      }
      setSourceData(map, SRC.jamLines, { type: 'FeatureCollection', features: lineFeats });
      setSourceData(map, SRC.jamBulbs, { type: 'FeatureCollection', features: bulbFeats });
      if (!reducedMotion && !pulseOff) startJamPulse();
      // Re-colour stalled trams when jam membership changes (REPLAY open set).
      if (slides.size > 0) {
        const stalledIds = new Set(
          jams.filter((x) => x.state !== 'cleared').flatMap((x) => x.member_ids),
        );
        for (const s of slides.values()) {
          if (stalledIds.has(s.id)) s.state = 'STALLED';
          else if (s.state === 'STALLED') s.state = 'MOVING';
        }
        paintVehicles();
      }
    });
  }

  function clearClosureOverlay(): void {
    if (!map) return;
    setSourceData(map, SRC.queue, emptyFc());
    setSourceData(map, SRC.queueHeld, emptyFc());
  }

  function setSnowdrift(input: SnowdriftInput | null): void {
    runOrQueue(() => {
      if (!map) return;
      lastSnow = input;
      if (!input) {
        setSourceData(map, SRC.snow, emptyFc());
        clearClosureOverlay();
        setSourceData(map, SRC.snowLabels, emptyFc());
        return;
      }

      // WHAT-IF closure: red glowing queue of length queue_m + held bulbs + stuck label.
      if (input.source === 'closure') {
        setSourceData(map, SRC.snow, emptyFc());
        const queueM = Math.max(0, input.step.queue_m ?? 0);
        const held = Math.max(0, Math.round(input.step.held));
        const prefer = new Set([
          ...input.blocked_edges,
          ...input.step.edges.map((e) => e.edge),
        ]);
        let queueGeom: [number, number][] = [];
        if (queueM > 0) {
          if (lastBlock?.kind === 'stop_area') {
            const areaKey = lastBlock.key;
            const platforms = new Set(
              bulbs
                .filter((b) => b.area_key === areaKey)
                .flatMap((b) => b.stop_ids),
            );
            queueGeom = buildUpstreamFromStop(edgeById, platforms, queueM, prefer);
          } else {
            const seedId = input.blocked_edges[0] ?? input.step.edges[0]?.edge;
            const seed = seedId ? edgeById.get(seedId) : undefined;
            if (seed && seed.geom.length >= 2) {
              const [bLat, bLon] = midpoint(seed.geom);
              queueGeom = buildUpstreamGeom(
                edgeById,
                seed.id,
                bLat,
                bLon,
                queueM,
                prefer,
              );
            }
          }
        }
        const queueFeats: Feature[] =
          queueGeom.length >= 2
            ? [
                {
                  type: 'Feature',
                  id: 'closure-queue',
                  properties: { id: 'closure-queue', kind: 'queue' },
                  geometry: { type: 'LineString', coordinates: geomToLineString(queueGeom) },
                },
              ]
            : [];
        const heldPts = spacedAlong(queueGeom, held);
        const heldFeats: Feature[] = heldPts.map((pt, i) => ({
          type: 'Feature',
          id: `held:${i}`,
          properties: { id: `held:${i}`, kind: 'held' },
          geometry: { type: 'Point', coordinates: toLngLat(pt[0], pt[1]) },
        }));
        setSourceData(map, SRC.queue, { type: 'FeatureCollection', features: queueFeats });
        setSourceData(map, SRC.queueHeld, { type: 'FeatureCollection', features: heldFeats });

        const labelFeats: Feature[] = [];
        if (held > 0 && queueGeom.length >= 1) {
          const [lat, lon] =
            queueGeom.length >= 2 ? midpoint(queueGeom) : queueGeom[0]!;
          labelFeats.push({
            type: 'Feature',
            id: 'queue-stuck-label',
            properties: {
              id: 'queue-stuck-label',
              label: queueStuckLabel(held, queueM),
              held,
              kind: 'stuck',
            },
            geometry: { type: 'Point', coordinates: toLngLat(lat, lon) },
          });
        }
        setSourceData(map, SRC.snowLabels, { type: 'FeatureCollection', features: labelFeats });
        return;
      }

      // Jam forecast Snowdrift (ice blue). Off under reduced motion.
      clearClosureOverlay();
      if (reducedMotion) {
        setSourceData(map, SRC.snow, emptyFc());
        setSourceData(map, SRC.snowLabels, emptyFc());
        return;
      }
      const snowFeats: Feature[] = [];
      for (const se of input.step.edges) {
        const edge = edgeById.get(se.edge);
        if (!edge || edge.geom.length < 2) continue;
        snowFeats.push({
          type: 'Feature',
          id: `${se.edge}:${se.plus_min}`,
          properties: { id: `${se.edge}:${se.plus_min}`, edge: se.edge, plus_min: se.plus_min },
          geometry: { type: 'LineString', coordinates: geomToLineString(edge.geom) },
        });
      }
      setSourceData(map, SRC.snow, { type: 'FeatureCollection', features: snowFeats });

      const labelFeats: Feature[] = [];
      const stepEdges = new Set(input.step.edges.map((e) => e.edge));
      for (const lab of input.labels) {
        if (!stepEdges.has(lab.edge)) continue;
        const edge = edgeById.get(lab.edge);
        if (!edge) continue;
        const [lat, lon] = midpoint(edge.geom);
        const tag =
          lab.plus_min === 10 ? '+10' : lab.plus_min === 20 ? '+20' : lab.plus_min === 30 ? '+30' : `+${lab.plus_min}`;
        labelFeats.push({
          type: 'Feature',
          id: `lab:${lab.plus_min}:${lab.edge}`,
          properties: { id: `lab:${lab.plus_min}:${lab.edge}`, label: tag, held: lab.held },
          geometry: { type: 'Point', coordinates: toLngLat(lat, lon) },
        });
      }
      setSourceData(map, SRC.snowLabels, { type: 'FeatureCollection', features: labelFeats });
    });
  }

  function setBlock(target: BlockTarget | null): void {
    runOrQueue(() => {
      if (!map) return;
      lastBlock = target;
      const lineFeats: Feature[] = [];
      const bulbFeats: Feature[] = [];
      const markFeats: Feature[] = [];
      if (target?.kind === 'edge') {
        const edge = edgeById.get(target.key);
        if (edge && edge.geom.length >= 2) {
          const [lat, lon] = midpoint(edge.geom);
          const bar = shortBlockBar(edge.geom, lat, lon);
          lineFeats.push({
            type: 'Feature',
            id: target.key,
            properties: { id: target.key },
            geometry: { type: 'LineString', coordinates: geomToLineString(bar) },
          });
          markFeats.push({
            type: 'Feature',
            id: `block-x:${target.key}`,
            properties: { id: `block-x:${target.key}` },
            geometry: { type: 'Point', coordinates: toLngLat(lat, lon) },
          });
        }
      } else if (target?.kind === 'stop_area') {
        // Dead bulbs at the stop only — not the whole leaving cables.
        for (const b of bulbs) {
          if (b.area_key !== target.key) continue;
          bulbFeats.push({
            type: 'Feature',
            id: b.id,
            properties: { id: b.id, area_key: b.area_key },
            geometry: { type: 'Point', coordinates: toLngLat(b.lat, b.lon) },
          });
          markFeats.push({
            type: 'Feature',
            id: `block-x:${b.id}`,
            properties: { id: `block-x:${b.id}` },
            geometry: { type: 'Point', coordinates: toLngLat(b.lat, b.lon) },
          });
        }
      }
      setSourceData(map, SRC.deadLines, { type: 'FeatureCollection', features: lineFeats });
      setSourceData(map, SRC.deadBulbs, { type: 'FeatureCollection', features: bulbFeats });
      setSourceData(map, SRC.blockMark, { type: 'FeatureCollection', features: markFeats });
    });
  }

  function setSelection(sel: Selection): void {
    runOrQueue(() => {
      if (!map) return;
      lastSel = sel;
      const feats: Feature[] = [];
      if (sel?.kind === 'jam') {
        const j = lastJams.find((x) => x.jam_id === sel.id);
        if (j) {
          feats.push({
            type: 'Feature',
            id: sel.id,
            properties: { id: sel.id },
            geometry: { type: 'Point', coordinates: toLngLat(j.lat, j.lon) },
          });
        }
      } else if (sel?.kind === 'stop') {
        const b = bulbs.find((x) => x.area_key === sel.id);
        if (b) {
          feats.push({
            type: 'Feature',
            id: sel.id,
            properties: { id: sel.id },
            geometry: { type: 'Point', coordinates: toLngLat(b.lat, b.lon) },
          });
        }
      }
      setSourceData(map, SRC.select, { type: 'FeatureCollection', features: feats });
    });
  }

  function startJamPulse(): void {
    cancelAnimationFrame(jamPulseRaf);
    if (!map || reducedMotion || pulseOff) {
      setJamOpacity(1);
      return;
    }
    const t0 = performance.now();
    const period = tokens.light.jamPulseMs;
    const tick = () => {
      if (destroyed || !map || pulseOff || reducedMotion) return;
      const t = (performance.now() - t0) / period;
      const o = 0.6 + 0.4 * (0.5 + 0.5 * Math.sin(t * Math.PI * 2));
      setJamOpacity(o);
      jamPulseRaf = requestAnimationFrame(tick);
    };
    jamPulseRaf = requestAnimationFrame(tick);
  }

  function startBlownPulse(): void {
    cancelAnimationFrame(blownPulseRaf);
    if (!map || reducedMotion || pulseOff) {
      setBlownFeaturedOpacity(1);
      return;
    }
    const t0 = performance.now();
    const period = tokens.light.jamPulseMs;
    const tick = () => {
      if (destroyed || !map || pulseOff || reducedMotion) return;
      if (!lastBlownPts.some((p) => p.featured)) {
        setBlownFeaturedOpacity(1);
        return;
      }
      const t = (performance.now() - t0) / period;
      const o = 0.7 + 0.3 * (0.5 + 0.5 * Math.sin(t * Math.PI * 2));
      setBlownFeaturedOpacity(o);
      blownPulseRaf = requestAnimationFrame(tick);
    };
    blownPulseRaf = requestAnimationFrame(tick);
  }

  function setJamOpacity(o: number): void {
    if (!map) return;
    // fade=1 → clearing jam (showcase): hold at ~25% while PhoneApp times it out.
    const fadeMul: unknown = [
      'case',
      ['==', ['to-number', ['get', 'fade']], 1],
      0.25,
      1,
    ];
    const lineOp: unknown = ['*', o, fadeMul];
    const glowOp: unknown = ['*', o * 0.62, fadeMul];
    const haloOp: unknown = ['*', o * 0.75, fadeMul];
    if (map.getLayer('fl-jam-glow')) map.setPaintProperty('fl-jam-glow', 'line-opacity', glowOp as never);
    if (map.getLayer('fl-jam-wire')) map.setPaintProperty('fl-jam-wire', 'line-opacity', lineOp as never);
    if (map.getLayer('fl-jam-bulb')) map.setPaintProperty('fl-jam-bulb', 'circle-opacity', lineOp as never);
    if (map.getLayer('fl-jam-halo')) map.setPaintProperty('fl-jam-halo', 'circle-opacity', haloOp as never);
  }

  /** Pulse only the featured blown bulb + its label; other blown bulbs stay steady. */
  function setBlownFeaturedOpacity(o: number): void {
    if (!map) return;
    const isFeat: unknown = ['==', ['to-number', ['get', 'featured']], 1];
    const bulbOp: unknown = ['case', isFeat, o, 1];
    const haloOp: unknown = ['case', isFeat, Math.min(0.7, o * 0.55), 0.28];
    // Keep the featured label readable while it pulses.
    const labelOp: unknown = ['case', isFeat, Math.max(0.85, o), 0];
    if (map.getLayer('fl-blown-bulb')) {
      map.setPaintProperty('fl-blown-bulb', 'circle-opacity', bulbOp as never);
    }
    if (map.getLayer('fl-blown-halo')) {
      map.setPaintProperty('fl-blown-halo', 'circle-opacity', haloOp as never);
    }
    if (map.getLayer('fl-blown-label')) {
      map.setPaintProperty('fl-blown-label', 'text-opacity', labelOp as never);
    }
  }

  function applyTramDim(on: boolean): void {
    if (!map) return;
    for (const layer of TRAM_OPACITY_LAYERS) {
      if (!map.getLayer(layer.id)) continue;
      const prop = layer.prop as 'circle-opacity';
      if (on) {
        map.setPaintProperty(layer.id, prop, TRAM_DIM);
      } else {
        const base = paint(layer.preset)[layer.prop];
        map.setPaintProperty(
          layer.id,
          prop,
          (base !== undefined ? base : 1) as never,
        );
      }
    }
  }

  function setTramDim(on: boolean): void {
    runOrQueue(() => applyTramDim(on));
  }

  function startFpsWatch(): void {
    cancelAnimationFrame(fpsRaf);
    let frames = 0;
    let last = performance.now();
    const tick = () => {
      if (destroyed || paused) return;
      frames++;
      const now = performance.now();
      if (now - last >= 1000) {
        const fps = frames / ((now - last) / 1000);
        frames = 0;
        last = now;
        // Warm-up: ignore the first seconds after topology (tile decode spike).
        if (readyAt > 0 && now - readyAt < FPS_GRACE_MS) {
          fpsRaf = requestAnimationFrame(tick);
          return;
        }
        if (fps < 30) {
          fpsGoodStreak = 0;
          emit('degraded', { fps });
          // DESIGN §10: drop jam pulse first; tails are STRETCH. Never kill gliding.
          if (!pulseOff) {
            pulseOff = true;
            setJamOpacity(1);
            cancelAnimationFrame(jamPulseRaf);
          }
        } else {
          fpsGoodStreak += 1;
          if (pulseOff && !reducedMotion && fpsGoodStreak >= FPS_RECOVER_S) {
            pulseOff = false;
            startJamPulse();
            if (lastBlownPts.some((p) => p.featured)) startBlownPulse();
          }
        }
      }
      fpsRaf = requestAnimationFrame(tick);
    };
    fpsRaf = requestAnimationFrame(tick);
  }

  function pauseInternal(): void {
    cancelAnimationFrame(slideRaf);
    cancelAnimationFrame(jamPulseRaf);
    cancelAnimationFrame(blownPulseRaf);
    cancelAnimationFrame(fpsRaf);
    map?.stop();
  }

  function resumeInternal(): void {
    if (!ready) return;
    if (!reducedMotion && !pulseOff) {
      startJamPulse();
      if (lastBlownPts.some((p) => p.featured)) startBlownPulse();
    }
    startFpsWatch();
    startSlideLoop();
    // re-apply snow if cleared by reduced motion flip
    if (lastSnow) setSnowdrift(lastSnow);
  }

  function fitCamera(bounds: Bounds, padding: Padding, maxZoom?: number, dur = FIT_MS): void {
    if (!map) return;
    map.fitBounds(
      [toLngLat(bounds.sw.lat, bounds.sw.lon), toLngLat(bounds.ne.lat, bounds.ne.lon)],
      {
        padding,
        maxZoom,
        duration: reducedMotion ? 0 : dur,
        essential: true,
      },
    );
  }

  const api: MapApi = {
    topology: () => publicTopo,
    setVehicles,
    setJams,
    setBlownBulbs,
    setSnowdrift,
    setBlock,
    setSelection,
    setTramDim,
    setDataMode: (mode) => {
      dataMode = mode;
      runOrQueue(() => {
        if (!map) return;
        if (mode === 'REPLAY') {
          setSourceData(map, SRC.flags, { type: 'FeatureCollection', features: [] });
        }
      });
    },
    setReducedMotion: (on) => {
      reducedMotion = on;
      runOrQueue(() => {
        if (!map) return;
        if (on) {
          pulseOff = true;
          setJamOpacity(1);
          setBlownFeaturedOpacity(1);
          cancelAnimationFrame(blownPulseRaf);
          if (lastSnow) {
            if (lastSnow.source === 'forecast') {
              setSourceData(map, SRC.snow, emptyFc());
              setSourceData(map, SRC.snowLabels, emptyFc());
            } else {
              // WHAT-IF queue stays visible under reduced motion (owner UX).
              setSnowdrift(lastSnow);
            }
          }
        } else {
          pulseOff = false;
          startJamPulse();
          if (lastBlownPts.some((p) => p.featured)) startBlownPulse();
          if (lastSnow) setSnowdrift(lastSnow);
        }
      });
    },
    fitStop: (areaKey, padding) => {
      runOrQueue(() => {
        const group = bulbs.filter((b) => b.area_key === areaKey);
        if (!group.length) return;
        const lat = group.reduce((s, b) => s + b.lat, 0) / group.length;
        const lon = group.reduce((s, b) => s + b.lon, 0) / group.length;
        fitCamera(
          {
            sw: { lat: lat - 0.002, lon: lon - 0.003 },
            ne: { lat: lat + 0.002, lon: lon + 0.003 },
          },
          padding,
        );
      });
    },
    fitNetwork: (padding) => {
      runOrQueue(() => {
        if (networkBounds) fitCamera(networkBounds, padding);
      });
    },
    fitBounds: (bounds, padding, maxZoom) => {
      runOrQueue(() => fitCamera(bounds, padding, maxZoom));
    },
    flyTo: (center: LatLon, zoom: number) => {
      runOrQueue(() => {
        map?.flyTo({
          center: toLngLat(center.lat, center.lon),
          zoom,
          duration: reducedMotion ? 0 : FIT_MS,
          essential: true,
        });
      });
    },
    pause: () => {
      paused = true;
      pauseInternal();
    },
    resume: () => {
      paused = false;
      resumeInternal();
    },
    on: (event, cb) => {
      listeners[event].add(cb as never);
      return () => {
        listeners[event].delete(cb as never);
      };
    },
    destroy: () => {
      destroyed = true;
      ready = false;
      pauseInternal();
      const dv = (container as HTMLElement & { __flDestroyVis?: () => void }).__flDestroyVis;
      dv?.();
      map?.remove();
      map = null;
      queue = [];
      slides.clear();
    },
  };

  void lastBlock;
  void lastSel;
  void lastBlown;

  return api;
}
