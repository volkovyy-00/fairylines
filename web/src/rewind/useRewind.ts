import { useEffect, useRef, useState, useEffectEvent } from 'react';

import type { ClockApi } from './clock';
import { asReplaySpeed } from './clock';
import { dayLandingMs } from './DayTrack';
import { fetchAnomalies, fetchHistoryIndex, fetchIncident } from './fetch';
import { honestyForMoment, isInsideGap, skipGapForward } from './gaps';
import type { RewindMapApi } from './map-bridge';
import { RewindPlayer, type PlayerFrame } from './player';
import {
  ceilTo5Min,
  formatDayLabel,
  formatHhMm,
  parseCompactT,
  parseIsoMs,
  pragueDay,
  snapTo10s,
  snapTo5Min,
  toCompactMark,
} from './time';
import type {
  AnomalyDay,
  AnomalyJam,
  HistoryIndex,
  ReplaySpeed,
  ReplayVehicle,
} from './types';

export type UseRewindArgs = {
  clock: ClockApi;
  map: RewindMapApi | null;
  /**
   * Optional index already loaded by L9 (same GET /api/history/index).
   * Unblocks the rewinder when the hook's own fetch is slow or failed once.
   */
  seedIndex?: HistoryIndex | null;
};

export type UseRewindResult = {
  index: HistoryIndex | null;
  anomalies: AnomalyDay | null;
  selectedDay: string | null;
  valueMs: number;
  playing: boolean;
  speed: ReplaySpeed;
  honesty: string | null;
  vehicles: ReplayVehicle[];
  badge: string | null;
  error: string | null;
  selectDay: (day: string) => void;
  seek: (ms: number) => void;
  seekCommit: (ms: number) => void;
  openJam: (jam: AnomalyJam) => void;
  togglePlay: () => void;
  /** Start playback if paused (Demo preset / deep link). */
  play: () => void;
  setSpeed: (speed: ReplaySpeed) => void;
  backToLive: () => void;
};

/**
 * Drives REPLAY from L1 clock + history/chunks. L9 mounts this with map + clock.
 * Never writes event facts; gaps come from the API (kickoff 3.12).
 * Chunk fetches run only while `t` is set (REPLAY) — never in LIVE.
 */
export function useRewind({ clock, map, seedIndex = null }: UseRewindArgs): UseRewindResult {
  const [index, setIndex] = useState<HistoryIndex | null>(null);
  const [anomalies, setAnomalies] = useState<AnomalyDay | null>(null);
  const [valueMs, setValueMs] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeedState] = useState<ReplaySpeed>(1);
  const [honesty, setHonesty] = useState<string | null>(null);
  const [vehicles, setVehicles] = useState<ReplayVehicle[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [selectedDay, setSelectedDay] = useState<string | null>(null);
  const [clockT, setClockT] = useState<string | null>(null);

  const playerRef = useRef<RewindPlayer | null>(null);
  const draggingRef = useRef(false);
  /** True while applyFrame is writing the clock — skip seek-echo. */
  const fromFrameRef = useRef(false);
  const speedRef = useRef<ReplaySpeed>(1);
  const mapRef = useRef(map);
  mapRef.current = map;
  speedRef.current = speed;
  /** Day switch → map places by vehicle_id with no residual glide. */
  const lastDayRef = useRef<string | null>(null);
  /** Throttle React/URL updates; map still gets every rAF sample. */
  const lastUiPushRef = useRef(0);
  /** Scrub seek → player ~5/s so trams + bulbs update while dragging. */
  const lastScrubSeekRef = useRef(0);
  const lastHonestyRef = useRef<string | null | undefined>(undefined);
  const vehiclesRef = useRef<ReplayVehicle[]>([]);
  const valueMsRef = useRef(0);

  const inReplay = clockT != null;

  /**
   * Player owns look-ahead lerp; always push slideMs 0 so the map does one
   * setData/GPU update for all trams per frame (no catch-up tween).
   */
  const pushVehicles = useEffectEvent((list: ReplayVehicle[], ms: number) => {
    const m = mapRef.current;
    if (!m) return;
    m.setDataMode('REPLAY');
    const ts = new Date(ms).toISOString();
    const day = pragueDay(ms);
    lastDayRef.current = day;
    m.setVehicles(
      {
        mode: 'REPLAY',
        ts,
        vehicles: list.map((v) => ({
          vehicle_id: v.vehicle_id,
          line: v.line,
          lat: v.lat,
          lon: v.lon,
          bearing: null,
          state: 'MOVING',
        })),
        flags: [],
      },
      { slideMs: 0 },
    );
  });

  const destroyPlayer = useEffectEvent(() => {
    playerRef.current?.destroy();
    playerRef.current = null;
  });

  const applyFrame = useEffectEvent((frame: PlayerFrame) => {
    vehiclesRef.current = frame.vehicles;
    valueMsRef.current = frame.ms;
    // Map every animation frame — continuous clock + look-ahead sample.
    pushVehicles(frame.vehicles, frame.ms);

    const now = performance.now();
    const honestyChanged = frame.honesty !== lastHonestyRef.current;
    const due = now - lastUiPushRef.current >= 100;
    if (!honestyChanged && !due && playerRef.current?.isPlaying) return;

    lastUiPushRef.current = now;
    lastHonestyRef.current = frame.honesty;
    setValueMs(frame.ms);
    setHonesty(frame.honesty);
    setVehicles(frame.vehicles);
    if (!draggingRef.current) {
      fromFrameRef.current = true;
      clock.set({ t: toCompactMark(frame.ms, true) });
      fromFrameRef.current = false;
    }
  });

  const goLive = useEffectEvent(() => {
    setPlaying(false);
    destroyPlayer();
    setVehicles([]);
    setHonesty(null);
    setValueMs(0);
    setSelectedDay(null);
    lastDayRef.current = null;
    vehiclesRef.current = [];
    valueMsRef.current = 0;
    clock.clearReplay();
    mapRef.current?.setDataMode('LIVE');
  });

  useEffect(() => {
    let cancelled = false;
    const load = (attempt: number) => {
      fetchHistoryIndex()
        .then((idx) => {
          if (cancelled) return;
          setIndex(idx);
          setError(null);
        })
        .catch((err: unknown) => {
          if (cancelled) return;
          if (attempt < 1) {
            load(attempt + 1);
            return;
          }
          setError(err instanceof Error ? err.message : 'history index failed');
        });
    };
    load(0);
    return () => {
      cancelled = true;
    };
  }, []);

  // L9 may finish the same index fetch first — adopt it so the sheet never
  // sticks on "History loading…" when /api/history/index already answered.
  useEffect(() => {
    if (!seedIndex || index) return;
    setIndex(seedIndex);
    setError(null);
  }, [seedIndex, index]);

  useEffect(() => {
    const apply = (t: string | null, x: ReplaySpeed) => {
      setSpeedState(x);
      setClockT(t);
      if (t == null) {
        setSelectedDay(null);
        setPlaying(false);
        setVehicles([]);
        setHonesty(null);
        setValueMs(0);
        destroyPlayer();
        return;
      }
      const ms = parseCompactT(t);
      if (ms == null) {
        clock.clearReplay();
        return;
      }
      if (!index) {
        setValueMs(ms);
        setSelectedDay(pragueDay(ms));
        return;
      }
      const first = parseIsoMs(index.first_ts);
      const last = parseIsoMs(index.last_ts);
      let msIn = ms;
      if (Number.isFinite(first) && Number.isFinite(last) && (ms < first || ms > last)) {
        // Same-day mark that floored below first_ts (day bulb): clamp up, don't bounce LIVE.
        if (ms < first && pragueDay(ms) === pragueDay(first)) {
          const clamped = ceilTo5Min(first);
          if (clamped < last) {
            msIn = clamped;
            clock.set({ t: toCompactMark(clamped) });
          } else {
            clock.clearReplay();
            return;
          }
        } else {
          clock.clearReplay();
          return;
        }
      }
      let target = snapTo10s(msIn);
      if (isInsideGap(target, index.gaps)) {
        const skipped = skipGapForward(target, index.gaps, index.last_ts);
        if (skipped == null) {
          clock.clearReplay();
          return;
        }
        target = skipped;
        clock.set({ t: toCompactMark(target, true) });
      }
      setSelectedDay(pragueDay(target));
      setValueMs(target);
      const h = honestyForMoment(target, index.first_ts, index.gaps);
      setHonesty(h.text);
      // Featured tap / URL t change must move the player (Play must not start on first_ts).
      if (!fromFrameRef.current && !draggingRef.current && playerRef.current) {
        const cur = playerRef.current.timeMs;
        if (!Number.isFinite(cur) || Math.abs(cur - target) >= 10_000) {
          void playerRef.current.seek(target);
        }
      }
    };

    const state = clock.get();
    apply(state.t, asReplaySpeed(state.x));
    return clock.subscribe((s) => apply(s.t, asReplaySpeed(s.x)));
  }, [clock, index]);

  useEffect(() => {
    if (!selectedDay) {
      setAnomalies(null);
      return;
    }
    let cancelled = false;
    fetchAnomalies(selectedDay)
      .then((a) => {
        if (!cancelled) setAnomalies(a);
      })
      .catch(() => {
        if (!cancelled) setAnomalies(null);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedDay]);

  // Create player only in REPLAY. LIVE must not seek/fetch chunks.
  // Depend on inReplay (boolean), not clockT — playback updates t every frame.
  useEffect(() => {
    if (!index || !inReplay) {
      destroyPlayer();
      return;
    }
    const tNow = clock.get().t;
    const fromClock = tNow ? parseCompactT(tNow) : null;
    const startMs =
      fromClock != null && Number.isFinite(fromClock)
        ? snapTo10s(fromClock)
        : parseIsoMs(index.first_ts);
    const player = new RewindPlayer(startMs, {
      firstTs: index.first_ts,
      lastTs: index.last_ts,
      gaps: index.gaps,
      speed: speedRef.current,
      onFrame: (f) => applyFrame(f),
      onLiveEdge: () => goLive(),
    });
    playerRef.current = player;
    void player.seek(startMs);
    return () => {
      player.destroy();
      if (playerRef.current === player) playerRef.current = null;
    };
  }, [index, inReplay, clock]);

  useEffect(() => {
    playerRef.current?.setSpeed(speed);
    // Speed re-anchors the continuous clock; re-push current sample immediately.
    if (map && inReplay && (vehiclesRef.current.length > 0 || honesty != null)) {
      pushVehicles(vehiclesRef.current, valueMsRef.current || valueMs);
    }
  }, [speed, map, inReplay]);

  // Map may finish init after the first seek — push the current frame once it exists.
  useEffect(() => {
    if (!map || !inReplay) return;
    pushVehicles(vehiclesRef.current.length ? vehiclesRef.current : vehicles, valueMsRef.current || valueMs);
  }, [map, inReplay]);

  useEffect(() => {
    if (!index || !playerRef.current) return;
    playerRef.current.setGaps(index.gaps, index.first_ts, index.last_ts);
  }, [index]);

  const selectDay = (day: string) => {
    if (!index) return;
    // Land on recorded range (not day 00:00 before first_ts — that bounced LIVE).
    const ms = dayLandingMs(day, index);
    if (ms == null) return;
    setSelectedDay(day);
    // Clear jam so L9 drops card / Snowdrift / ring (addendum E).
    clock.set({ t: toCompactMark(ms), jam: null });
    void playerRef.current?.seek(ms);
  };

  const seek = (ms: number) => {
    draggingRef.current = true;
    valueMsRef.current = ms;
    setValueMs(ms);
    setSelectedDay(pragueDay(ms));
    if (index) {
      const h = honestyForMoment(ms, index.first_ts, index.gaps);
      setHonesty(h.text);
      if (h.kind != null) {
        vehiclesRef.current = [];
        setVehicles([]);
        pushVehicles([], ms);
        return;
      }
    }
    // Live scrub: load chunk + sample trams while dragging (~5/s).
    const now = performance.now();
    if (now - lastScrubSeekRef.current >= 200) {
      lastScrubSeekRef.current = now;
      void playerRef.current?.seek(ms);
    }
  };

  const seekCommit = (ms: number) => {
    draggingRef.current = false;
    if (!index) return;
    const first = parseIsoMs(index.first_ts);
    const last = parseIsoMs(index.last_ts);
    let target = snapTo5Min(ms);
    // Snap onto recorded range — ceil past first_ts so we never bounce LIVE.
    if (Number.isFinite(first) && target < first) target = ceilTo5Min(first);
    if (Number.isFinite(last) && target >= last) {
      goLive();
      return;
    }
    if (isInsideGap(target, index.gaps)) {
      const skipped = skipGapForward(target, index.gaps, index.last_ts);
      if (skipped == null) {
        setHonesty('No recording for this time');
        setVehicles([]);
        pushVehicles([], target);
        return;
      }
      target = skipped;
    }
    setSelectedDay(pragueDay(target));
    clock.set({ t: toCompactMark(target) });
    void playerRef.current?.seek(target);
  };

  const openJam = (jam: AnomalyJam) => {
    if (!index) return;
    const detect = parseIsoMs(jam.t_detect);
    if (!Number.isFinite(detect)) return;
    let target = snapTo10s(detect);
    if (isInsideGap(target, index.gaps)) {
      const skipped = skipGapForward(target, index.gaps, index.last_ts);
      if (skipped == null) return;
      target = skipped;
    }
    clock.set({ t: toCompactMark(target, true), jam: jam.jam_id, x: speed });
    void playerRef.current?.seek(target);
    void fetchIncident(jam.jam_id).catch(() => {
      /* L9 owns the card; seek is enough here */
    });
  };

  const togglePlay = () => {
    const p = playerRef.current;
    if (!p) return;
    if (playing) {
      p.pause();
      setPlaying(false);
    } else {
      p.play();
      setPlaying(true);
    }
  };

  const play = () => {
    const p = playerRef.current;
    if (!p || playing) return;
    p.play();
    setPlaying(true);
  };

  const setSpeed = (s: ReplaySpeed) => {
    speedRef.current = s;
    setSpeedState(s);
    clock.set({ x: s });
    playerRef.current?.setSpeed(s);
    if (inReplay) pushVehicles(vehiclesRef.current, valueMsRef.current || valueMs);
  };

  const badge =
    clockT != null && Number.isFinite(valueMs) && valueMs > 0
      ? `REPLAY · ${formatDayLabel(valueMs)} ${formatHhMm(valueMs)} · ${speed}×`
      : null;

  return {
    index,
    anomalies,
    selectedDay,
    valueMs,
    playing,
    speed,
    honesty,
    vehicles,
    badge,
    error,
    selectDay,
    seek,
    seekCommit,
    openJam,
    togglePlay,
    play,
    setSpeed,
    backToLive: goLive,
  };
}
