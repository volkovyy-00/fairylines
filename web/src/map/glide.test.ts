import { describe, expect, it } from 'vitest';
import {
  GLIDE,
  glideAdvance,
  glideBuffered,
  glidePlace,
  glidePush,
  glideRate,
  glideStart,
} from './glide';

const LIVE = { jumpM: 1000, hintMs: 45_000 };
/** ~111 m per 0.001° of latitude. */
const lat = (m: number) => 50 + m / 111_195;

function run(g: ReturnType<typeof glideStart>, ms: number, step = 100): void {
  for (let t = 0; t < ms; t += step) glideAdvance(g, step);
}

describe('glide queue', () => {
  it('glides over the tram’s own fix_ts delta', () => {
    const g = glideStart(lat(0), 14.4, 1000);
    expect(glidePush(g, lat(300), 14.4, 1040, LIVE)).toBe('glide');
    expect(g.segs).toEqual([{ lat: lat(300), lon: 14.4, dur: 40_000 }]);
  });

  it('clamps the duration to 10–60 s', () => {
    const g = glideStart(lat(0), 14.4, 1000);
    glidePush(g, lat(20), 14.4, 1003, LIVE);
    glidePush(g, lat(400), 14.4, 1203, LIVE);
    expect(g.segs.map((s) => s.dur)).toEqual([GLIDE.minMs, GLIDE.maxMs]);
  });

  it('an unchanged or older fix does not touch the glide', () => {
    const g = glideStart(lat(0), 14.4, 1000);
    glidePush(g, lat(300), 14.4, 1040, LIVE);
    run(g, 5_000);
    const before = JSON.stringify(g);
    expect(glidePush(g, lat(300), 14.4, 1040, LIVE)).toBe('same');
    // Stale CDN copy of an earlier snapshot.
    expect(glidePush(g, lat(0), 14.4, 1000, LIVE)).toBe('same');
    expect(JSON.stringify(g)).toBe(before);
  });

  it('plays queued fixes in order instead of re-aiming mid-glide', () => {
    const g = glideStart(lat(0), 14.4, 1000);
    glidePush(g, lat(400), 14.4, 1040, LIVE);
    run(g, 10_000);
    glidePush(g, lat(800), 14.4, 1080, LIVE); // arrives early
    expect(g.segs).toHaveLength(2);
    // Still heading for the first fix at its original pace (10 m/s).
    const at10 = g.lat;
    run(g, 1_000);
    expect((g.lat - at10) * 111_195).toBeCloseTo(10, 0);
  });

  it('never moves faster than the recorded segment speed × maxRate', () => {
    const g = glideStart(lat(0), 14.4, 1000);
    for (let i = 1; i <= 6; i++) glidePush(g, lat(i * 300), 14.4, 1000 + i * 30, LIVE);
    let worst = 0;
    for (let t = 0; t < 600_000; t += 100) {
      const b = g.lat;
      glideAdvance(g, 100);
      worst = Math.max(worst, ((g.lat - b) * 111_195) / 0.1);
    }
    expect(worst).toBeLessThanOrEqual(10 * GLIDE.maxRate + 0.01);
    expect(g.lat).toBeCloseTo(lat(1800), 9);
    expect(g.segs).toHaveLength(0);
  });

  it('jumps when the new fix is farther than jumpM from the previous fix', () => {
    const g = glideStart(lat(0), 14.4, 1000);
    expect(glidePush(g, lat(1200), 14.4, 1090, LIVE)).toBe('jump');
    expect(g.segs).toHaveLength(0);
    expect(g.lat).toBe(lat(1200));
    // REPLAY threshold is tighter.
    const r = glideStart(lat(0), 14.4, null);
    expect(glidePush(r, lat(350), 14.4, null, { jumpM: 300, hintMs: 0, durMs: 10_000 })).toBe(
      'jump',
    );
  });

  it('stretches a too-fast glide down to cruising speed, inside the clamp', () => {
    const g = glideStart(lat(0), 14.4, 1000);
    // 500 m with a 6 s fix_ts delta: 10 s would be 50 m/s.
    expect(glidePush(g, lat(500), 14.4, 1006, LIVE)).toBe('glide');
    expect(g.segs[0]!.dur).toBeCloseTo((500 / GLIDE.cruiseMps) * 1000, -2);
    expect(g.segs[0]!.dur).toBeLessThanOrEqual(GLIDE.maxMs);
  });

  it('jumps on an impossible speed (GPS glitch) even under jumpM', () => {
    const g = glideStart(lat(0), 14.4, 1000);
    // 990 m fits a 60 s glide at tram speed; 2.5 km cannot be stretched enough.
    expect(glidePush(g, lat(990), 14.4, 1005, { ...LIVE, jumpM: 5000 })).toBe('glide');
    const h = glideStart(lat(0), 14.4, 1000);
    expect(glidePush(h, lat(2500), 14.4, 1005, { ...LIVE, jumpM: 5000 })).toBe('jump');
  });

  it('eases down as the buffer runs low, then stops exactly on the fix', () => {
    expect(glideRate(GLIDE.taperMs * 2)).toBe(1);
    expect(glideRate(GLIDE.taperMs / 2)).toBeCloseTo(0.5, 5);
    expect(glideRate(1)).toBe(GLIDE.minRate);
    const g = glideStart(lat(0), 14.4, 1000);
    glidePush(g, lat(300), 14.4, 1030, LIVE);
    run(g, 600_000);
    expect(g.segs).toHaveLength(0);
    expect(g.lat).toBe(lat(300));
    expect(glideAdvance(g, 100)).toBe(false);
  });

  it('catches up when a backlog builds and drops an absurd one', () => {
    expect(glideRate(GLIDE.catchupMs * 3)).toBe(GLIDE.maxRate);
    const g = glideStart(lat(0), 14.4, 1000);
    for (let i = 1; i <= 5; i++) glidePush(g, lat(i * 100), 14.4, 1000 + i * 60, LIVE);
    expect(glideBuffered(g)).toBe(300_000);
    glidePush(g, lat(600), 14.4, 1360, LIVE);
    // Backlog dropped: resumes from the previous newest fix.
    expect(g.lat).toBe(lat(500));
    expect(glideBuffered(g)).toBe(60_000);
  });

  it('glidePlace drops the queue at the newest fix', () => {
    const g = glideStart(lat(0), 14.4, 1000);
    glidePush(g, lat(300), 14.4, 1030, LIVE);
    glidePush(g, lat(500), 14.4, 1060, LIVE);
    glidePlace(g);
    expect(g.lat).toBe(lat(500));
    expect(glideBuffered(g)).toBe(0);
    expect(g.fixTs).toBe(1060);
  });
});
