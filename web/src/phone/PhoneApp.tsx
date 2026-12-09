/**
 * 7.9 Phone screen. Mounted from App.tsx named slots.
 * Uses web/src/data/clock.ts for URL keys; mounts L10 rewind slots when provided.
 */

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react';
import { DEMO_STOP } from '../config';
import { appMode, type ClockState } from '../data/clock';
import {
  pageClock,
  parseCompactT,
  RewinderFull,
  RewinderHalf,
  useRewind,
} from '../rewind';
import {
  fetchAnomalies,
  fetchClosure,
  fetchHistoryIndex,
  fetchIncident,
  fetchLiveFile,
  fetchLiveIncidents,
  fetchPresets,
  fetchStats,
} from './api';
import {
  blockConsentLabel,
  type PendingBlock,
} from './blockConsent';
import {
  buildReplayBulbs,
  jamActiveAt,
  jamTimeMs,
  pragueDayKey,
  replayBiggestJamLabel,
  type ReplayBulbMark,
} from './blownMarks';
import {
  forecastMadeAtLabel,
  fmtHm,
  humanEdgeLabel,
  humanStopLabel,
  isHiddenJam,
  isOpenJam,
  parseTs,
  toCompactMark,
} from './format';
import { buildCard } from './incident/cardCopy';
import { IncidentCard } from './incident/IncidentCard';
import {
  applyLaunchFrame,
  buildVehicleFrame,
  forecastToSnowdrift,
  jamBounds,
  jamFileToMapJam,
  liveOpenJams,
  liveToMapJams,
  normalizeIncidents,
  sheetPadding,
} from './mapBridge';
import {
  buildSeedFrames,
  fetchRecentSteps,
  SEED_WAIT_MS,
  type SeedStep,
} from './liveSeed';
import type { CreateMap, MapApi, Topology } from './mapTypes';
import {
  observedStuckCount,
  pickObservedMinute,
} from './observedAt';
import {
  historyLoadStatus,
  pickRecentJams,
  resolveJamStopNames,
  seeAllRewinderLabel,
} from './recentJams';
import {
  demoReplayLabel,
  demoReplayStartMs,
  JAM_FADE_MS,
  JAM_FLASH_MS,
  jamOpenedToast,
  newlyClearedJamIds,
  newlyOpenedJamIds,
  replayJamsToMapJams,
  type ShowcaseJam,
} from './replayShowcase';
import { About } from './sheet/About';
import { BlockConsent } from './sheet/BlockConsent';
import { ClosureSheet } from './sheet/ClosureSheet';
import { CountersRow } from './sheet/CountersRow';
import { Hero, OtherJamRow } from './sheet/Hero';
import { JamToast } from './sheet/JamToast';
import { JamsHereSince } from './sheet/JamsHereSince';
import { RecentJams } from './sheet/RecentJams';
import { Sheet } from './sheet/Sheet';
import { SnowdriftRow } from './sheet/SnowdriftRow';
import { StatusBadge } from './sheet/StatusBadge';
import type {
  AreaJamDot,
  ClosureResponse,
  HistoryIndex,
  HistoryJamMark,
  JamFile,
  LiveFile,
  LiveIncidents,
  LiveJam,
  ObservedMinute,
  Preset,
  SheetHeight,
  Stats,
} from './types';
import { PINNED_PRESET_ID, WEBGL2_FALLBACK } from './types';
import { useClock } from './useClock';
import { isTram } from './vehicleState';

export interface PhoneAppProps {
  /** Map factory from web/src/map (stub at M0, real at 7.8). */
  createMap: CreateMap;
}

function sheetPx(height: SheetHeight, tallHalf: boolean): number {
  if (typeof window === 'undefined') return 400;
  const vh = window.innerHeight;
  if (height === 'peek') return 132;
  if (height === 'full') return Math.round(vh * 0.88);
  return Math.round(vh * (tallHalf ? 0.6 : 0.48));
}

function pragueToday(): string {
  const t = new Date(Date.now() + 3600_000);
  const y = t.getUTCFullYear();
  const m = String(t.getUTCMonth() + 1).padStart(2, '0');
  const d = String(t.getUTCDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

/** Fallback glide duration when a LIVE fix carries no fix_ts. */
const LIVE_SLIDE_HINT_MS = 45_000;
/** Tab hidden longer than this → LIVE restarts with a fresh seed (createMap drops its queues). */
const LIVE_RESEED_AFTER_MS = 5_000;

function speedOf(c: ClockState): 1 | 10 | 60 {
  return c.x ?? 1;
}

export function PhoneApp({ createMap }: PhoneAppProps) {
  const { state: clockState, set: setClock } = useClock();
  const mapEl = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapApi | null>(null);
  const launched = useRef(false);
  const closureCache = useRef<Map<string, ClosureResponse>>(new Map());
  const incidentsRef = useRef<LiveIncidents | null>(null);

  const [mapApi, setMapApi] = useState<MapApi | null>(null);
  /** Topology loads async after map create — keep a copy so Recent jams can resolve names. */
  const [topology, setTopology] = useState<Topology | null>(null);
  const [history, setHistory] = useState<HistoryIndex | null>(null);
  const rewind = useRewind({
    clock: pageClock,
    map: mapApi,
    seedIndex: history,
  });
  const today = pragueToday();

  const [webglOk, setWebglOk] = useState(true);
  const [height, setHeight] = useState<SheetHeight>('peek');
  const [incidentsRaw, setIncidentsRaw] = useState<LiveIncidents | null>(null);
  const [live, setLive] = useState<LiveFile | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [presets, setPresets] = useState<Preset[]>([]);
  const [todayJams, setTodayJams] = useState<HistoryJamMark[]>([]);
  const [areaMarks, setAreaMarks] = useState<AreaJamDot[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const blownByIdRef = useRef<Map<string, ReplayBulbMark>>(new Map());
  /** First LIVE frame after leaving REPLAY/WHAT-IF places instantly. */
  const liveInstantRef = useRef(false);
  const [jamFile, setJamFile] = useState<JamFile | null>(null);
  const [ownerFile, setOwnerFile] = useState<JamFile | null>(null);
  const [featuredFile, setFeaturedFile] = useState<JamFile | null>(null);
  const [closure, setClosure] = useState<ClosureResponse | null>(null);
  const [sliderMin, setSliderMin] = useState(0);
  const [ageS, setAgeS] = useState(0);
  const [nowTick, setNowTick] = useState(0);
  /** Map tap selection — WHAT-IF starts only after consent confirm. */
  const [pendingBlock, setPendingBlock] = useState<PendingBlock | null>(null);
  const pendingBlockRef = useRef<PendingBlock | null>(null);
  pendingBlockRef.current = pendingBlock;
  const frozenLiveRef = useRef<LiveFile | null>(null);
  /**
   * Recent recorded steps used to pre-fill tram glides when LIVE (re)starts.
   * null = still loading (first LIVE frame waits ≤ SEED_WAIT_MS for it).
   */
  const [seed, setSeed] = useState<{ steps: SeedStep[] } | null>(null);
  const seedPendingRef = useRef(true);
  /** Bumped when the tab comes back after a long absence. */
  const [liveEpoch, setLiveEpoch] = useState(0);
  /** Prefetched jam files for REPLAY stuck-tram membership + human names. */
  const jamFilesRef = useRef<Map<string, JamFile>>(new Map());
  const [jamFilesTick, setJamFilesTick] = useState(0);
  const [toastMsg, setToastMsg] = useState<string | null>(null);
  const [flashIds, setFlashIds] = useState<string[]>([]);
  const [fadingIds, setFadingIds] = useState<string[]>([]);
  const prevReplayMsRef = useRef(0);
  const toastedIdsRef = useRef<Set<string>>(new Set());
  const demoPlayRef = useRef(false);

  /** Real stop names + same-stop / depot jams removed, once, for every consumer. */
  const incidents = useMemo(
    () => (incidentsRaw ? normalizeIncidents(incidentsRaw, topology) : null),
    [incidentsRaw, topology],
  );

  const mode = appMode(clockState);
  const replay = mode === 'REPLAY';
  const blocking = mode === 'WHAT-IF';
  const tallHalf = blocking || replay;

  useEffect(() => {
    incidentsRef.current = incidents;
  }, [incidents]);

  // Back from a hidden tab: the map dropped its queued motion, so re-seed.
  useEffect(() => {
    let hiddenAt = 0;
    const onVis = () => {
      if (document.visibilityState === 'hidden') {
        hiddenAt = performance.now();
      } else if (hiddenAt && performance.now() - hiddenAt > LIVE_RESEED_AFTER_MS) {
        hiddenAt = 0;
        setLiveEpoch((n) => n + 1);
      }
    };
    document.addEventListener('visibilitychange', onVis);
    return () => document.removeEventListener('visibilitychange', onVis);
  }, []);

  // LIVE (re)start: fetch the last ~90 s of recorded tram positions once.
  useEffect(() => {
    seedPendingRef.current = true;
    setSeed(null);
    if (replay || blocking) return;
    let cancelled = false;
    const settle = (steps: SeedStep[]) => {
      if (cancelled) return;
      // A real seed may still replace the timeout's empty one until the
      // first LIVE frame has used it.
      setSeed((cur) =>
        cur && (cur.steps.length > 0 || !seedPendingRef.current) ? cur : { steps },
      );
    };
    const timer = window.setTimeout(() => settle([]), SEED_WAIT_MS);
    void fetchRecentSteps(Date.now())
      .then(settle)
      .catch(() => settle([]));
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [replay, blocking, liveEpoch]);

  useEffect(() => {
    if (blocking) setPendingBlock(null);
  }, [blocking]);

  useEffect(() => {
    const id = window.setInterval(() => setNowTick((n) => n + 1), 1000);
    return () => window.clearInterval(id);
  }, []);

  const clockRef = useRef(clockState);
  clockRef.current = clockState;

  const dismissPendingBlock = useCallback(() => {
    setPendingBlock(null);
    const map = mapRef.current;
    if (!map) return;
    if (!clockRef.current.block) {
      map.setBlock(null);
      map.setSelection(null);
    }
  }, []);

  const offerBlock = useCallback((pending: PendingBlock, map: MapApi) => {
    if (appMode(clockRef.current) === 'WHAT-IF') return;
    setPendingBlock(pending);
    map.setSelection(
      pending.kind === 'stop_area' ? { kind: 'stop', id: pending.key } : null,
    );
    map.setBlock(
      pending.kind === 'stop_area'
        ? { kind: 'stop_area', key: pending.key }
        : { kind: 'edge', key: pending.key },
    );
    if (pending.kind === 'stop_area') {
      map.fitStop(pending.key, sheetPadding(sheetPx('peek', false)));
    }
  }, []);

  const confirmBlock = useCallback(() => {
    const prev = pendingBlockRef.current;
    if (!prev) return;
    setPendingBlock(null);
    setSliderMin(0);
    setSelectedId(null);
    setJamFile(null);
    setOwnerFile(null);
    setClock({ block: prev.key, min: 30, t: null, jam: null });
    setHeight('half');
  }, [setClock]);

  /**
   * Frame a jam (its stretch + both stops) in the map area the sheet leaves
   * free. createMap falls back to a plain fly-to if the padding cannot fit.
   */
  const fitJam = useCallback(
    (
      m: MapApi,
      jam: { jam_id: string; edge: string; lat: number; lon: number },
      select = true,
    ) => {
      const bounds = jamBounds(jam, m.topology());
      if (!bounds) return;
      m.setBlock(null);
      if (select) m.setSelection({ kind: 'jam', id: jam.jam_id });
      try {
        m.fitBounds(bounds, sheetPadding(sheetPx('half', true)), 15);
      } catch {
        /* map not ready — ignore */
      }
    },
    [],
  );

  const selectJam = useCallback(
    (jamId: string, map?: MapApi | null) => {
      setPendingBlock(null);
      setSelectedId(jamId);
      // LIVE pick: clear t so badge/sheet stay LIVE (never keep a stale replay mark).
      setClock({ jam: jamId, t: null, block: null, min: null });
      setHeight('half');
      const m = map ?? mapRef.current;
      const jam = incidentsRef.current?.jams.find((j) => j.jam_id === jamId);
      if (m && jam) fitJam(m, jam);
    },
    [fitJam, setClock],
  );

  // Map bootstrap
  useEffect(() => {
    const el = mapEl.current;
    if (!el) return;
    let map: MapApi;
    try {
      map = createMap(el, { mode: 'phone', pixelRatioCap: 2 });
    } catch {
      setWebglOk(false);
      return;
    }
    mapRef.current = map;
    setMapApi(map);
    setTopology(map.topology());
    const topoPoll = window.setInterval(() => {
      const t = map.topology();
      if (t) {
        setTopology(t);
        window.clearInterval(topoPoll);
      }
    }, 500);
    const unsubs = [
      map.on('unavailable', () => setWebglOk(false)),
      map.on('ready', () => {
        setTopology(map.topology());
      }),
      map.on('tap-stop', ({ area_key }) => {
        offerBlock({ kind: 'stop_area', key: area_key }, map);
      }),
      map.on('tap-edge', ({ edge }) => {
        offerBlock({ kind: 'edge', key: edge }, map);
      }),
      map.on('tap-jam', ({ jam_id }) => {
        const liveOpen = incidentsRef.current?.jams.find(
          (j) => j.jam_id === jam_id && isOpenJam(j.state),
        );
        if (liveOpen) {
          selectJam(jam_id, map);
          return;
        }
        const mark = blownByIdRef.current.get(jam_id);
        if (mark) {
          setPendingBlock(null);
          setClock({
            t: toCompactMark(new Date(mark.t_detect)),
            jam: mark.jam_id,
            x: speedOf(clockRef.current),
            block: null,
            min: null,
          });
          setSelectedId(mark.jam_id);
          setHeight('half');
          return;
        }
        selectJam(jam_id, map);
      }),
      map.on('tap-empty', () => {
        setPendingBlock((prev) => {
          if (!prev) return null;
          if (!clockRef.current.block) {
            map.setBlock(null);
            map.setSelection(null);
          }
          return null;
        });
      }),
    ];
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    map.setReducedMotion(mq.matches);
    const onMq = () => map.setReducedMotion(mq.matches);
    mq.addEventListener('change', onMq);
    return () => {
      window.clearInterval(topoPoll);
      mq.removeEventListener('change', onMq);
      unsubs.forEach((u) => u());
      map.destroy();
      mapRef.current = null;
      setMapApi(null);
      setTopology(null);
    };
  }, [createMap, selectJam, offerBlock]);

  // Polls
  useEffect(() => {
    let cancelled = false;
    const poll = async () => {
      // Independent: a failed stats / live-file fetch must not drop fresh jams.
      const [inc, lf, st] = await Promise.allSettled([
        fetchLiveIncidents(),
        fetchLiveFile(),
        fetchStats(),
      ]);
      if (cancelled) return;
      if (inc.status === 'fulfilled') setIncidentsRaw(inc.value);
      if (lf.status === 'fulfilled') setLive(lf.value);
      if (st.status === 'fulfilled') setStats(st.value);
      /* rejected → keep last good */
    };
    void poll();
    const id = window.setInterval(poll, 10_000);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, []);

  useEffect(() => {
    void fetchPresets().then(setPresets).catch(() => undefined);
    void fetchHistoryIndex()
      .then(setHistory)
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const marks: AreaJamDot[] = [];
      if (history) {
        for (const j of history.jams) {
          marks.push({
            jam_id: j.jam_id,
            t_detect: j.t_detect,
            area_name: j.area_name,
          });
        }
      }
      let todayRows: HistoryJamMark[] = [];
      try {
        const day = await fetchAnomalies(pragueToday());
        todayRows = day.jams;
        for (const j of day.jams) {
          if (!marks.some((m) => m.jam_id === j.jam_id)) {
            marks.push({
              jam_id: j.jam_id,
              t_detect: j.t_detect,
              area_name: j.area_name,
            });
          }
        }
      } catch {
        /* today optional */
      }
      if (!cancelled) {
        setAreaMarks(marks);
        setTodayJams(todayRows);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [history]);

  /** All known history/anomaly jams for the showcase (no ids typed in). */
  const showcaseJams = useMemo((): ShowcaseJam[] => {
    const byId = new Map<string, ShowcaseJam>();
    const dayJams = rewind.anomalies?.jams ?? [];
    const hist = history?.jams ?? [];
    for (const j of [...hist, ...todayJams, ...dayJams]) {
      // Same rule as LIVE: no same-stop or depot jams on the replay map / toasts.
      if (isHiddenJam(j) || isHiddenJam(resolveJamStopNames(j, topology))) continue;
      byId.set(j.jam_id, {
        jam_id: j.jam_id,
        edge: j.edge,
        from_name: j.from_name,
        to_name: j.to_name,
        t_start: j.t_start,
        t_detect: j.t_detect,
        t_clear: j.t_clear,
        n_queued: j.n_queued,
        severity: j.severity,
      });
    }
    return [...byId.values()];
  }, [history, todayJams, rewind.anomalies, topology]);

  /** Past jams only in REPLAY: bulbs for jams active at the replayed clock. */
  const replayBulbs = useMemo(() => {
    if (!replay || rewind.valueMs <= 0) return [] as ReplayBulbMark[];
    const sources = showcaseJams.map((j) => {
      const file = jamFilesRef.current.get(j.jam_id);
      if (file) return { ...j, lat: file.lat, lon: file.lon };
      if (featuredFile && j.jam_id === featuredFile.jam_id) {
        return { ...j, lat: featuredFile.lat, lon: featuredFile.lon };
      }
      if (jamFile && j.jam_id === jamFile.jam_id) {
        return { ...j, lat: jamFile.lat, lon: jamFile.lon };
      }
      return j;
    });
    return buildReplayBulbs(sources, rewind.valueMs);
  }, [
    replay,
    rewind.valueMs,
    showcaseJams,
    featuredFile,
    jamFile,
    jamFilesTick,
  ]);

  const activeShowcase = useMemo(() => {
    if (!replay || rewind.valueMs <= 0) return [] as ShowcaseJam[];
    return showcaseJams.filter((j) => jamActiveAt(j, rewind.valueMs));
  }, [replay, rewind.valueMs, showcaseJams]);

  useEffect(() => {
    blownByIdRef.current = new Map(replayBulbs.map((m) => [m.jam_id, m]));
  }, [replayBulbs]);

  // Prefetch jam files for the selected REPLAY day (stuck trams + stop names).
  useEffect(() => {
    if (!replay) return;
    const day = rewind.selectedDay;
    const candidates = showcaseJams.filter((j) => {
      if (day && pragueDayKey(j.t_start) !== day) return false;
      return !jamFilesRef.current.has(j.jam_id);
    });
    if (candidates.length === 0) return;
    let cancelled = false;
    void (async () => {
      let added = 0;
      for (const j of candidates.slice(0, 40)) {
        if (cancelled) return;
        try {
          const file = await fetchIncident(j.jam_id);
          jamFilesRef.current.set(j.jam_id, file);
          added++;
        } catch {
          /* optional */
        }
      }
      if (!cancelled && added > 0) setJamFilesTick((n) => n + 1);
    })();
    return () => {
      cancelled = true;
    };
  }, [replay, rewind.selectedDay, showcaseJams]);

  // While playing: toast + flash on open, fade on clear.
  useEffect(() => {
    if (!replay || rewind.valueMs <= 0) {
      prevReplayMsRef.current = 0;
      toastedIdsRef.current.clear();
      return;
    }
    const at = rewind.valueMs;
    const prev = prevReplayMsRef.current;
    prevReplayMsRef.current = at;

    if (!rewind.playing) return;

    const opened = newlyOpenedJamIds(showcaseJams, prev, at).filter(
      (id) => !toastedIdsRef.current.has(id),
    );
    const cleared = newlyClearedJamIds(showcaseJams, prev, at);

    if (opened.length) {
      for (const id of opened) toastedIdsRef.current.add(id);
      setFlashIds((cur) => [...new Set([...cur, ...opened])]);
      const first = showcaseJams.find((j) => j.jam_id === opened[0]);
      if (first) {
        const file = jamFilesRef.current.get(first.jam_id);
        setToastMsg(
          jamOpenedToast(
            {
              edge: first.edge,
              from_name: file?.from_name ?? first.from_name,
              to_name: file?.to_name ?? first.to_name,
              n_queued:
                file != null
                  ? observedStuckCount(pickObservedMinute(file.observed, at)) ||
                    first.n_queued
                  : first.n_queued,
            },
            topology,
          ),
        );
      }
      window.setTimeout(() => {
        setFlashIds((cur) => cur.filter((id) => !opened.includes(id)));
      }, JAM_FLASH_MS);
      window.setTimeout(() => setToastMsg(null), 3200);
    }

    if (cleared.length) {
      setFadingIds((cur) => [...new Set([...cur, ...cleared])]);
      window.setTimeout(() => {
        setFadingIds((cur) => cur.filter((id) => !cleared.includes(id)));
      }, JAM_FADE_MS);
    }
  }, [
    replay,
    rewind.valueMs,
    rewind.playing,
    showcaseJams,
    topology,
  ]);

  // LIVE: no past-jam bulbs. REPLAY: bulbs for jams open at replayed time (+ flash).
  useEffect(() => {
    const map = mapApi ?? mapRef.current;
    if (!map) return;
    if (!replay || blocking) {
      map.setBlownBulbs([]);
      return;
    }
    const flash = new Set(flashIds);
    map.setBlownBulbs(
      replayBulbs.map((m) => ({
        jam_id: m.jam_id,
        edge: m.edge,
        count: m.count,
        featured: flash.has(m.jam_id),
        label: null,
        lat: m.lat,
        lon: m.lon,
      })),
    );
  }, [replayBulbs, replay, blocking, mapApi, flashIds]);

  // REPLAY: red jam stretch + stuck trams for every jam open at the handle.
  useEffect(() => {
    const map = mapApi ?? mapRef.current;
    if (!map) return;
    if (!replay || blocking) return;
    const fading = new Set(fadingIds);
    const maps = replayJamsToMapJams(
      activeShowcase,
      showcaseJams,
      jamFilesRef.current,
      rewind.valueMs,
      fading,
    );
    if (maps.length === 0 && jamFile) {
      map.setJams([jamFileToMapJam(jamFile)]);
      return;
    }
    map.setJams(maps);
  }, [
    replay,
    blocking,
    mapApi,
    activeShowcase,
    showcaseJams,
    rewind.valueMs,
    fadingIds,
    jamFile,
    jamFilesTick,
  ]);

  // Demo preset: after clock seek lands, start 60× playback.
  useEffect(() => {
    if (!demoPlayRef.current || !replay || !rewind.index) return;
    if (rewind.valueMs <= 0) return;
    demoPlayRef.current = false;
    rewind.setSpeed(60);
    rewind.play();
  }, [replay, rewind.index, rewind.valueMs, rewind]);

  useEffect(() => {
    // Day switch / clear jam in REPLAY: drop card, Snowdrift, ring (addendum E).
    if (replay) {
      if (clockState.jam) {
        setSelectedId(clockState.jam);
        return;
      }
      setSelectedId(null);
      setJamFile(null);
      setOwnerFile(null);
      const map = mapRef.current;
      map?.setSnowdrift(null);
      map?.setSelection(null);
      map?.setJams([]);
      return;
    }

    // LIVE: only open detector jams. Drop orphan ?jam= (featured/deep-link without t)
    // so the sheet never sticks on Demo/OBSERVED/Snowdrift from a past jam.
    const clearStaleLiveSelection = () => {
      setSelectedId(null);
      setJamFile(null);
      setOwnerFile(null);
      const map = mapRef.current;
      map?.setSnowdrift(null);
      map?.setSelection(null);
    };

    if (clockState.jam) {
      const openLive = incidents?.jams.find(
        (j) => j.jam_id === clockState.jam && isOpenJam(j.state) && !isHiddenJam(j),
      );
      if (!openLive) {
        if (clockState.jam != null) setClock({ jam: null });
        clearStaleLiveSelection();
      } else {
        setSelectedId(clockState.jam);
        return;
      }
    }

    if (selectedId) {
      const openLive = incidents?.jams.find(
        (j) => j.jam_id === selectedId && isOpenJam(j.state) && !isHiddenJam(j),
      );
      if (!openLive) {
        clearStaleLiveSelection();
      } else {
        return;
      }
    }

    if (!incidents) return;
    const open = incidents.jams.find(
      (j) => isOpenJam(j.state) && !isHiddenJam(j),
    );
    if (open) setSelectedId(open.jam_id);
  }, [incidents, clockState.jam, selectedId, replay, setClock]);

  useEffect(() => {
    if (!selectedId) {
      setJamFile(null);
      return;
    }
    let cancelled = false;
    const load = async () => {
      try {
        const file = await fetchIncident(selectedId);
        if (cancelled) return;
        setJamFile(file);
        if (file.part_of) {
          const owner = await fetchIncident(file.part_of);
          if (!cancelled) setOwnerFile(owner);
        } else setOwnerFile(null);
      } catch {
        /* keep */
      }
    };
    void load();
    const id = window.setInterval(load, 10_000);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, [selectedId]);

  useEffect(() => {
    const id = stats?.featured_jam_id;
    if (!id) {
      setFeaturedFile(null);
      return;
    }
    void fetchIncident(id)
      .then(setFeaturedFile)
      .catch(() => setFeaturedFile(null));
  }, [stats?.featured_jam_id]);

  useEffect(() => {
    const block = clockState.block;
    const min = clockState.min ?? 30;
    if (!block) {
      setClosure(null);
      mapRef.current?.setBlock(null);
      mapRef.current?.setSnowdrift(null);
      return;
    }
    const key = `${block}|${min}`;
    const cached = closureCache.current.get(key);
    const run = async () => {
      try {
        const body =
          cached ??
          (await fetchClosure('now', block, min).catch(async (e) => {
            const status = (e as { status?: number }).status;
            if (status === 429 || status === 503) {
              const near = [...closureCache.current.entries()].find(([k]) =>
                k.startsWith(`${block}|`),
              );
              if (near) return near[1];
            }
            throw e;
          }));
        closureCache.current.set(key, body);
        setClosure(body);
        const map = mapRef.current;
        if (!map) return;
        const target =
          body.target_kind === 'stop_area'
            ? ({ kind: 'stop_area' as const, key: block })
            : ({ kind: 'edge' as const, key: block });
        map.setBlock(target);
        const pad = sheetPadding(sheetPx('half', true));
        if (body.target_kind === 'stop_area') {
          map.fitStop(block, pad);
        } else {
          // Frame the blocked stretch above the half sheet so the ✕ / queue show.
          const topo = map.topology();
          const edge = topo?.edges.find((e) => e.id === block);
          const from = edge && topo?.stops.find((s) => s.id === edge.from);
          const to = edge && topo?.stops.find((s) => s.id === edge.to);
          if (from && to) {
            const latPad = 0.0015;
            const lonPad = 0.002;
            map.fitBounds(
              {
                sw: {
                  lat: Math.min(from.lat, to.lat) - latPad,
                  lon: Math.min(from.lon, to.lon) - lonPad,
                },
                ne: {
                  lat: Math.max(from.lat, to.lat) + latPad,
                  lon: Math.max(from.lon, to.lon) + lonPad,
                },
              },
              pad,
              16,
            );
          }
        }
      } catch {
        /* leave prior */
      }
    };
    void run();
  }, [clockState.block, clockState.min]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !closure || !clockState.block) return;
    const frame = closure.frames.find((f) => f.m === sliderMin) ?? closure.frames[0];
    if (!frame) return;
    const edges = frame.edges.map(([edge, held]) => ({
      edge,
      held,
      plus_min: sliderMin <= 10 ? 10 : sliderMin <= 20 ? 20 : 30,
    }));
    map.setSnowdrift({
      source: 'closure',
      blocked_edges: closure.blocked_edges,
      step: {
        plus_min: sliderMin,
        edges,
        held: frame.held,
        lines: frame.lines,
        queue_m: frame.queue_m,
      },
      // Map draws one "N trams stuck · Xm" label from queue_m; no +10/+20/+30.
      labels: [],
    });
  }, [closure, sliderMin, clockState.block]);

  // LIVE vehicles only — REPLAY frames are owned by L10 useRewind.
  // WHAT-IF freezes the frame at the consent-confirm moment and dims sparks.
  // createMap glides each tram over its own fix_ts delta (10–60 s); unchanged
  // fixes do not restart mid-glide.
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (replay) {
      liveInstantRef.current = true;
      frozenLiveRef.current = null;
      map.setTramDim(false);
      return;
    }
    if (blocking) {
      liveInstantRef.current = true;
      if (!frozenLiveRef.current && live) frozenLiveRef.current = live;
      const snap = frozenLiveRef.current;
      if (!snap || !incidents) return;
      map.setDataMode('LIVE');
      // Same frozen fixes every run: glides already queued finish, nothing restarts.
      map.setVehicles(buildVehicleFrame(snap, incidents, 'LIVE'), {
        slideMs: LIVE_SLIDE_HINT_MS,
      });
      map.setTramDim(true);
      return;
    }
    frozenLiveRef.current = null;
    map.setTramDim(false);
    if (!live || !incidents) return;
    map.setDataMode('LIVE');
    // Vehicles wait (≤ SEED_WAIT_MS) for the seed on a LIVE (re)start; jams never wait.
    if (!seedPendingRef.current || seed) {
      const instant = liveInstantRef.current;
      liveInstantRef.current = false;
      const frame = buildVehicleFrame(live, incidents, 'LIVE');
      let seeded = false;
      if (seedPendingRef.current && seed) {
        seedPendingRef.current = false;
        // Place each tram where it was ~90 s ago, then queue its recorded moves.
        const frames = buildSeedFrames(seed.steps, frame);
        frames.forEach((f, i) =>
          map.setVehicles(f, { slideMs: i === 0 ? 0 : LIVE_SLIDE_HINT_MS }),
        );
        seeded = frames.length > 0;
      }
      // slideMs is a fallback hint; createMap glides each tram over its own fix_ts delta.
      map.setVehicles(frame, {
        slideMs: instant && !seeded ? 0 : LIVE_SLIDE_HINT_MS,
      });
    }
    // LIVE map: only open jams from the live detector (no past-jam bulbs).
    map.setJams(liveToMapJams(incidents.jams));
    // Never draw a replay/featured Snowdrift while the clock says LIVE.
    const liveOpenFile =
      jamFile &&
      jamFile.mode !== 'replay' &&
      selectedId &&
      jamFile.jam_id === selectedId
        ? jamFile
        : null;
    if (liveOpenFile) {
      const fc = liveOpenFile.forecasts.at(-1);
      if (fc) map.setSnowdrift(forecastToSnowdrift(fc, liveOpenFile.jam_key));
      else map.setSnowdrift(null);
    } else {
      map.setSnowdrift(null);
    }
    if (selectedId) map.setSelection({ kind: 'jam', id: selectedId });
  }, [live, incidents, jamFile, selectedId, replay, blocking, seed]);

  // Selected jam: Snowdrift + selection ring while in REPLAY (stretch from open set).
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !replay || !jamFile) return;
    const fc = jamFile.forecasts.at(-1);
    if (fc && stats?.featured_jam_id === jamFile.jam_id) {
      map.setSnowdrift(forecastToSnowdrift(fc, jamFile.jam_key));
    } else {
      map.setSnowdrift(null);
    }
    if (selectedId) map.setSelection({ kind: 'jam', id: selectedId });
  }, [replay, jamFile, selectedId, stats?.featured_jam_id]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !incidents || launched.current) return;
    launched.current = true;
    const featuredArea = featuredFile?.area?.name ?? featuredFile?.from_name ?? null;
    applyLaunchFrame(
      map,
      incidents,
      sheetPx(height, tallHalf),
      DEMO_STOP,
      featuredArea,
    );
  }, [incidents, featuredFile, height, tallHalf]);

  useEffect(() => {
    if (!live) return;
    const age = Math.max(
      0,
      Math.floor((Date.now() - new Date(live.ts).getTime()) / 1000),
    );
    setAgeS(age);
  }, [live, nowTick]);

  const openJams = useMemo(
    () => liveOpenJams(incidents?.jams ?? []),
    [incidents],
  );
  const hero: LiveJam | null = openJams[0] ?? null;
  const selectedLive =
    incidents?.jams.find((j) => j.jam_id === selectedId) ?? hero;
  const otherOpen = openJams.filter((j) => j.jam_id !== (selectedLive?.jam_id ?? ''));

  /** Show on map — live incident or loaded jam file (replay). */
  const showOnMap = useCallback(() => {
    const m = mapRef.current;
    if (!m) return;
    if (selectedLive && isOpenJam(selectedLive.state) && !replay) {
      selectJam(selectedLive.jam_id);
      return;
    }
    if (jamFile) {
      setPendingBlock(null);
      setSelectedId(jamFile.jam_id);
      setHeight('half');
      fitJam(m, { ...jamFile, edge: jamFile.jam_key });
    }
  }, [fitJam, jamFile, replay, selectJam, selectedLive]);

  /** Fit the map to the jam whenever a replay jam file opens / changes. */
  useEffect(() => {
    if (!replay || !jamFile) return;
    if (!Number.isFinite(jamFile.lat) || !Number.isFinite(jamFile.lon)) return;
    const m = mapRef.current;
    if (!m) return;
    // Defer one frame so MapLibre has committed REPLAY mode / sheet padding.
    const id = window.requestAnimationFrame(() => {
      fitJam(m, { ...jamFile, edge: jamFile.jam_key });
    });
    return () => window.cancelAnimationFrame(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- refit only when the jam changes
  }, [replay, jamFile?.jam_id, jamFile?.lat, jamFile?.lon, fitJam]);

  /** Handle time for observed[] bind — rewind ms, else URL t, else jam detect. */
  const replayHandleMs = useMemo(() => {
    if (!replay) return 0;
    if (rewind.valueMs > 0) return rewind.valueMs;
    if (clockState.t) {
      const fromCompact = parseCompactT(clockState.t);
      if (fromCompact != null) return fromCompact;
      const iso = parseTs(clockState.t).getTime();
      if (Number.isFinite(iso)) return iso;
    }
    if (jamFile?.t_detect) return parseTs(jamFile.t_detect).getTime();
    return 0;
  }, [replay, rewind.valueMs, clockState.t, jamFile?.t_detect]);

  /**
   * Jam the replay hero describes: the selected one, else (e.g. the "Watch the
   * jam build up" lead-in, which selects nothing) the jam open at the replayed
   * time — the featured jam first, then the longest queue.
   */
  const replayHeroFile = useMemo((): JamFile | null => {
    if (!replay) return null;
    if (jamFile) return jamFile;
    if (activeShowcase.length === 0) return null;
    const featuredId = stats?.featured_jam_id;
    const pick =
      activeShowcase.find((j) => j.jam_id === featuredId) ??
      [...activeShowcase].sort((a, b) => b.n_queued - a.n_queued)[0]!;
    return (
      jamFilesRef.current.get(pick.jam_id) ??
      (featuredFile?.jam_id === pick.jam_id ? featuredFile : null)
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps -- jamFilesTick tracks jamFilesRef
  }, [replay, jamFile, activeShowcase, stats?.featured_jam_id, featuredFile, jamFilesTick]);

  /** Observed minute for the replay handle (not the clearing `.at(-1)` tail). */
  const replayObserved: ObservedMinute | null = useMemo(() => {
    if (!replay || !replayHeroFile) return null;
    return pickObservedMinute(replayHeroFile.observed, replayHandleMs);
  }, [replay, replayHeroFile, replayHandleMs]);

  /** REPLAY hero from jam file — OBSERVED stuck count, never live empty copy. */
  const replayHeroJam = useMemo((): LiveJam | null => {
    const jamFile = replayHeroFile;
    if (!replay || !jamFile) return null;
    const obs = replayObserved;
    const stuck =
      observedStuckCount(obs) ||
      jamFile.area?.trams_n ||
      0;
    const names = resolveJamStopNames(
      {
        edge: jamFile.jam_key,
        from_name: jamFile.from_name,
        to_name: jamFile.to_name,
      },
      topology,
    );
    return {
      jam_id: jamFile.jam_id,
      state: jamFile.t_clear ? 'CLEARED' : 'INCIDENT',
      edge: jamFile.jam_key,
      from_name: names.from_name,
      to_name: names.to_name,
      area_name: humanStopLabel(
        jamFile.area?.name ?? names.from_name,
        names.from_name,
      ),
      lat: jamFile.lat,
      lon: jamFile.lon,
      t_start: jamFile.t_start,
      t_detect: jamFile.t_detect,
      t_clear: jamFile.t_clear,
      n_queued: stuck,
      lines: obs?.lines?.length
        ? obs.lines
        : (jamFile.area?.lines ?? []),
      severity: jamFile.severity.level,
      severity_score: jamFile.severity.score,
      part_of: jamFile.part_of,
      members: obs?.vehicles ?? [],
      kind: jamFile.kind,
      mode: jamFile.mode,
      incident_id: jamFile.betterstack?.incident_id ?? null,
    };
  }, [replay, replayHeroFile, replayObserved, topology]);

  const tramsNow = useMemo(() => {
    if (replay) return rewind.vehicles.length;
    if (!live) return null;
    return live.v.filter((v) => isTram(v.vehicle_id)).length;
  }, [live, replay, rewind.vehicles]);

  const tramLabel = useMemo(() => {
    if (!replay) return null;
    if (rewind.valueMs > 0) {
      return `trams at ${fmtHm(new Date(rewind.valueMs).toISOString())}`;
    }
    if (clockState.t) {
      const hm = clockState.t.slice(9, 13);
      if (hm.length === 4) return `trams at ${hm.slice(0, 2)}:${hm.slice(2)}`;
    }
    return null;
  }, [replay, rewind.valueMs, clockState.t]);

  /** Replayed clock only — never live feed `ts` / wall-clock today. */
  const replayTs = useMemo(() => {
    if (!replay) return null;
    if (rewind.valueMs > 0) return new Date(rewind.valueMs).toISOString();
    return clockState.t;
  }, [replay, rewind.valueMs, clockState.t]);

  const backToLive = useCallback(() => {
    rewind.backToLive();
    setPendingBlock(null);
    setSelectedId(null);
    setJamFile(null);
    setOwnerFile(null);
    setClosure(null);
    setSliderMin(0);
    setHeight('peek');
    frozenLiveRef.current = null;
    liveInstantRef.current = true;
    const map = mapRef.current;
    if (!map) return;
    map.setBlock(null);
    map.setSnowdrift(null);
    map.setSelection(null);
    map.setBlownBulbs([]);
    map.setTramDim(false);
    map.setDataMode('LIVE');
  }, [rewind]);

  /** LIVE empty CTA: open the rewinder (full sheet) at recording start. */
  const openRewinder = useCallback(() => {
    const first = stats?.first_ts ?? history?.first_ts ?? null;
    if (first) {
      setClock({
        t: toCompactMark(new Date(first)),
        jam: null,
        x: 1,
        block: null,
        min: null,
      });
    }
    setHeight('full');
  }, [stats?.first_ts, history?.first_ts, setClock]);

  const openRecentJam = useCallback(
    (jamId: string, tDetect: string) => {
      setPendingBlock(null);
      setClock({
        t: toCompactMark(new Date(tDetect)),
        jam: jamId,
        x: speedOf(clockRef.current),
        block: null,
        min: null,
      });
      setSelectedId(jamId);
      setHeight('half');
    },
    [setClock],
  );

  const recentRows = useMemo(() => {
    if (replay || openJams.length > 0) return [];
    const marks = history?.jams ?? [];
    if (marks.length === 0) return [];
    return pickRecentJams(marks, 5, topology);
  }, [replay, openJams.length, history, topology]);

  const seeAllLabel = seeAllRewinderLabel(stats?.jams ?? history?.jams.length);

  const halfHistoryStatus = historyLoadStatus({
    indexReady: rewind.index != null,
    error: rewind.error,
    phoneHistoryReady: history != null,
  });
  const fullHistoryStatus = halfHistoryStatus;

  const pinnedPreset =
    presets.find((p) => p.id === PINNED_PRESET_ID) ?? presets[0] ?? null;

  const card = useMemo(() => {
    if (!jamFile) return null;
    return buildCard(jamFile, {
      featuredJamId: stats?.featured_jam_id ?? null,
      ownerFile,
      ownerLive: jamFile.part_of
        ? incidents?.jams.find((j) => j.jam_id === jamFile.part_of) ?? null
        : null,
      liveNQueued: selectedLive?.n_queued,
    });
  }, [jamFile, stats?.featured_jam_id, ownerFile, incidents, selectedLive]);

  const replayFeatured = () => {
    const id = stats?.featured_jam_id;
    if (!id || !featuredFile) return;
    const t = toCompactMark(new Date(featuredFile.t_detect));
    setClock({ t, jam: id, x: 60, block: null, min: null });
    setSelectedId(id);
    setHeight('half');
  };

  /** Demo start from featured jam time (stats/history) — ~14 min before open. */
  const demoStartMs = useMemo(() => {
    const src = featuredFile?.t_start ?? featuredFile?.t_detect;
    if (!src) return NaN;
    return demoReplayStartMs(jamTimeMs(src));
  }, [featuredFile]);

  /** "Watch the 2 Dec jam build up" — LIVE sheet only, never inside the replay sheet. */
  const demoLabel = Number.isFinite(demoStartMs)
    ? demoReplayLabel(demoStartMs)
    : null;

  const startDemoReplay = () => {
    if (!Number.isFinite(demoStartMs)) return;
    setPendingBlock(null);
    demoPlayRef.current = true;
    toastedIdsRef.current.clear();
    prevReplayMsRef.current = 0;
    setClock({
      t: toCompactMark(new Date(demoStartMs)),
      jam: null,
      x: 60,
      block: null,
      min: null,
    });
    setSelectedId(null);
    setHeight('half');
    // No jam is selected during the lead-in, so frame the featured jam here.
    const m = mapRef.current;
    if (m && featuredFile) {
      fitJam(m, { ...featuredFile, edge: featuredFile.jam_key }, false);
    }
  };

  const startPreset = (p: Preset) => {
    setPendingBlock(null);
    setClock({ block: p.target, min: p.minutes, t: null, jam: null });
    setHeight('half');
    setSliderMin(0);
  };

  const consentLabel = pendingBlock
    ? blockConsentLabel(pendingBlock, mapApi?.topology() ?? null)
    : '';

  if (!webglOk) {
    return (
      <div className="fl-phone fl-no-webgl">
        <p>{WEBGL2_FALLBACK}</p>
      </div>
    );
  }

  const pinned =
    !blocking && pinnedPreset ? (
      <button
        type="button"
        className="fl-pinned"
        onClick={() => startPreset(pinnedPreset)}
      >
        <span>Block the track here: {pinnedPreset.label}</span>
        <span className="fl-muted">
          {pinnedPreset.trams_per_h} trams/h · {pinnedPreset.lines_n} lines
        </span>
      </button>
    ) : null;

  const closureLabel = (() => {
    if (
      pinnedPreset &&
      clockState.block === pinnedPreset.target
    ) {
      return pinnedPreset.label;
    }
    if (!clockState.block) return 'Block';
    return blockConsentLabel(
      clockState.block.startsWith('area:')
        ? { kind: 'stop_area', key: clockState.block }
        : { kind: 'edge', key: clockState.block },
      mapApi?.topology() ?? null,
    );
  })();

  return (
    <div className="fl-phone">
      <div className="slot-hud" data-slot="hud">
        <StatusBadge
          mode={mode}
          ageS={ageS}
          replayTs={replayTs}
          speed={speedOf(clockState)}
          onExitWhatIf={blocking ? backToLive : undefined}
        />
      </div>
      <div ref={mapEl} className="fl-map slot-map" data-slot="map" aria-label="Map" />

      {!topology ? (
        <div className="fl-load-hint" role="status">
          <p className="fl-load-hint__brand">Fairy Lines</p>
          <p className="fl-load-hint__line">Loading tram lines…</p>
        </div>
      ) : null}

      <JamToast message={toastMsg} />

      {pendingBlock && !blocking ? (
        <BlockConsent
          label={consentLabel}
          onConfirm={confirmBlock}
          onDismiss={dismissPendingBlock}
        />
      ) : null}

      <div className="slot-phone-host" data-slot="phone">
        <Sheet
          height={height}
          tallHalf={tallHalf}
          onHeight={setHeight}
          pinned={
            height === 'peek' || replay ? undefined : pinned
          }
        >
          {blocking && closure ? (
            <ClosureSheet
              label={closureLabel}
              closure={closure}
              blockMin={(clockState.min ?? 30) as 10 | 20 | 30 | 60}
              sliderMin={sliderMin}
              onBlockMin={(m) => setClock({ min: m })}
              onSlider={setSliderMin}
              onClear={() => {
                backToLive();
              }}
            />
          ) : (
            <>
              {replay ? (
                <button
                  type="button"
                  className="fl-jam-row"
                  onClick={backToLive}
                >
                  Back to live
                </button>
              ) : null}

              <Hero
                jam={
                  replay
                    ? replayHeroJam
                    : selectedLive && isOpenJam(selectedLive.state)
                      ? selectedLive
                      : hero
                }
                liveTs={incidents?.ts ?? null}
                tramsNow={replay || openJams.length === 0 ? tramsNow : null}
                openCount={replay ? 0 : openJams.length}
                tramLabel={tramLabel}
                observed={Boolean(replay && replayHeroJam)}
                jamsLastDays={
                  !replay && openJams.length === 0 ? (stats?.jams ?? null) : null
                }
              />

              {!replay &&
                otherOpen.map((j) => (
                  <OtherJamRow
                    key={j.jam_id}
                    jam={j}
                    onSelect={(id) => selectJam(id)}
                  />
                ))}

              {!replay && !hero ? (
                <RecentJams
                  rows={recentRows}
                  seeAllLabel={seeAllLabel}
                  onOpenJam={openRecentJam}
                  onSeeAll={openRewinder}
                />
              ) : null}

              {!replay && !hero && stats?.featured_jam_id && featuredFile ? (
                <button
                  type="button"
                  className="fl-jam-row"
                  onClick={replayFeatured}
                >
                  {replayBiggestJamLabel(featuredFile.t_detect)}
                </button>
              ) : null}

              {/* Featured-jam lead-in: offered from LIVE, hidden once a replay is open. */}
              {!replay && demoLabel ? (
                <button
                  type="button"
                  className="fl-jam-row fl-demo-link"
                  onClick={startDemoReplay}
                >
                  {demoLabel}
                </button>
              ) : null}

              {(replay && jamFile) ||
              (!replay &&
                selectedLive &&
                isOpenJam(selectedLive.state) &&
                !isHiddenJam(selectedLive)) ? (
                <JamsHereSince
                  areaName={humanStopLabel(
                    jamFile?.area?.name ??
                      selectedLive?.area_name ??
                      jamFile?.from_name ??
                      '',
                    humanEdgeLabel(
                      jamFile?.from_name ?? selectedLive?.from_name,
                      jamFile?.to_name ?? selectedLive?.to_name,
                      'This stop',
                    ),
                  )}
                  firstTs={stats?.first_ts ?? history?.first_ts ?? null}
                  marks={areaMarks}
                  selectedJamId={selectedId}
                  onSelect={(jamId, tDetect) => {
                    setClock({
                      t: toCompactMark(new Date(tDetect)),
                      jam: jamId,
                      x: speedOf(clockState),
                      block: null,
                      min: null,
                    });
                    setSelectedId(jamId);
                    setHeight('half');
                  }}
                />
              ) : null}

              {/* One Time/Play/speed set: half when not full; full sheet uses RewinderFull only. */}
              {replay && height !== 'full' ? (
                <div className="slot-rewind-half" data-slot="rewind-half">
                  {rewind.index == null ? (
                    halfHistoryStatus ? (
                      <p className="fl-history-status" role="status">
                        {halfHistoryStatus}
                      </p>
                    ) : null
                  ) : (
                    <RewinderHalf
                      rewind={rewind}
                      today={today}
                      ready={stats?.first_ts != null}
                    />
                  )}
                </div>
              ) : null}

              {!blocking &&
              jamFile &&
              (replay || jamFile.mode !== 'replay') ? (
                <SnowdriftRow
                  forecast={jamFile.forecasts.at(-1) ?? null}
                  asofLabel={
                    jamFile.mode === 'replay' &&
                    stats?.featured_jam_id === jamFile.jam_id &&
                    jamFile.forecasts.at(-1)
                      ? forecastMadeAtLabel(jamFile.forecasts.at(-1)!.asof)
                      : null
                  }
                />
              ) : null}

              {card && (replay || (jamFile && jamFile.mode !== 'replay')) ? (
                <IncidentCard card={card} />
              ) : null}

              {(replay && jamFile) ||
              (!replay &&
                selectedLive &&
                isOpenJam(selectedLive.state)) ? (
                <button
                  type="button"
                  className="fl-jam-row"
                  onClick={showOnMap}
                >
                  Show on map
                </button>
              ) : null}

              {height === 'full' ? (
                <>
                  <div className="slot-rewind-full" data-slot="rewind-full">
                    {rewind.index == null ? (
                      fullHistoryStatus ? (
                        <p className="fl-history-status" role="status">
                          {fullHistoryStatus}
                        </p>
                      ) : null
                    ) : (
                      <RewinderFull
                        rewind={rewind}
                        today={today}
                        ready={stats?.first_ts != null}
                      />
                    )}
                  </div>
                  {stats ? <CountersRow stats={stats} /> : null}
                  <About />
                </>
              ) : null}
            </>
          )}
        </Sheet>
      </div>
    </div>
  );
}
