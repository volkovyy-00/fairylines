import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { Chunk } from './types';
import { RewindPlayer } from './player';
import { clearChunkCache } from './fetch';
import { PREFETCH_AHEAD_MS, prefetchKeys } from './chunk';

function tinyChunk(startIso: string): Chunk {
  return {
    v: 1,
    day: '2026-12-02',
    start: startIso,
    step_s: 10,
    veh: [
      ['service-0-1', 'L1', 't1'],
      ['service-0-2', 'L2', 't2'],
    ],
    f0: [
      [5_008_000, 1_440_000],
      [5_009_000, 1_441_000],
    ],
    d: [
      [
        [0, 40, 0],
        [1, 40, 0],
      ],
      [
        [0, 40, 0],
        [1, 40, 0],
      ],
    ],
  };
}

describe('prefetchKeys', () => {
  it('covers ~2 min of replay time ahead regardless of speed', () => {
    const ms = Date.parse('2026-12-02T09:50:00+01:00');
    const keys1 = prefetchKeys(ms, 1);
    const keys60 = prefetchKeys(ms, 60);
    expect(keys1.length).toBeGreaterThanOrEqual(1);
    expect(keys60.map((k) => `${k.day}/${k.hhmm}`)).toEqual(
      keys1.map((k) => `${k.day}/${k.hhmm}`),
    );
    // Horizon reaches into the next 5-min chunk when near a boundary.
    const nearEnd = Date.parse('2026-12-02T09:53:00+01:00');
    const ahead = prefetchKeys(nearEnd, 60);
    expect(ahead.length).toBeGreaterThanOrEqual(2);
    expect(PREFETCH_AHEAD_MS).toBe(2 * 60_000);
  });
});

describe('RewindPlayer continuous clock', () => {
  beforeEach(() => {
    clearChunkCache();
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        // /chunks/v1/2026-12-02/0950.json.gz
        const m = url.match(/\/chunks\/v1\/(\d{4}-\d{2}-\d{2})\/(\d{4})\.json/);
        if (!m) {
          return new Response('{}', { status: 404 });
        }
        const hh = m[2]!.slice(0, 2);
        const mm = m[2]!.slice(2);
        const start = `${m[1]}T${hh}:${mm}:00+01:00`;
        return new Response(JSON.stringify(tinyChunk(start)), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }),
    );
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.useRealTimers();
    clearChunkCache();
  });

  it('advances replay_time continuously with wall clock × speed, not per snapshot', async () => {
    vi.useFakeTimers({ toFake: ['performance', 'requestAnimationFrame'] });
    const start = Date.parse('2026-12-02T09:50:00+01:00');
    const frames: number[] = [];
    const player = new RewindPlayer(start, {
      firstTs: '2026-12-02T09:00:00+01:00',
      lastTs: '2026-12-02T12:00:00+01:00',
      gaps: [],
      speed: 60,
      onFrame: (f) => frames.push(f.ms),
      onLiveEdge: () => {},
    });

    await player.seek(start);
    frames.length = 0;

    // Anchor at t=1000ms performance clock.
    performance.now = () => 1000;
    let rafCb: FrameRequestCallback | null = null;
    vi.stubGlobal('requestAnimationFrame', (cb: FrameRequestCallback) => {
      rafCb = cb;
      return 1;
    });
    vi.stubGlobal('cancelAnimationFrame', () => {});

    player.play();
    expect(rafCb).not.toBeNull();

    // 250 ms wall → 250 * 60 = 15_000 ms of replay
    performance.now = () => 1250;
    rafCb!(1250);
    expect(player.timeMs).toBe(start + 15_000);

    // Another 100 ms wall → +6_000 replay
    const cb2 = rafCb!;
    performance.now = () => 1350;
    cb2(1350);
    expect(player.timeMs).toBe(start + 21_000);

    // Mid-step sample (not snapped to 10 s) — continuous clock.
    expect(player.timeMs % 10_000).not.toBe(0);

    player.destroy();
  });

  it('lerps vehicle positions between recorded fixes during play', async () => {
    const start = Date.parse('2026-12-02T09:50:00+01:00');
    let lastLat: number | null = null;
    const player = new RewindPlayer(start, {
      firstTs: '2026-12-02T09:00:00+01:00',
      lastTs: '2026-12-02T12:00:00+01:00',
      gaps: [],
      speed: 1,
      onFrame: (f) => {
        const v = f.vehicles.find((x) => x.vehicle_id === 'service-0-1');
        if (v) lastLat = v.lat;
      },
      onLiveEdge: () => {},
    });

    await player.seek(start);
    expect(lastLat).toBeCloseTo(50.08, 5);

    // 5 s into the first 10 s step — halfway of +40 e5 (= 0.0004°)
    await player.seek(start + 5_000);
    expect(lastLat).toBeCloseTo(50.08 + 0.0002, 5);

    player.destroy();
  });
});
