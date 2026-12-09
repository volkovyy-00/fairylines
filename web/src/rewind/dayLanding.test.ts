import { describe, expect, it } from 'vitest';

import { dayLandingMs } from './DayTrack';
import { ceilTo5Min, parseDoorDetectMs, parseIsoMs, snapTo5Min } from './time';
import type { HistoryIndex } from './types';

const index: Pick<HistoryIndex, 'first_ts' | 'last_ts' | 'gaps' | 'days'> = {
  // 11:25:22 Prague — floor snap to 11:25 is BEFORE first (the LIVE bounce).
  first_ts: '2026-11-30T10:25:22+00:00',
  last_ts: '2026-12-09T12:00:00+00:00',
  gaps: [],
  days: [
    { day: '2026-11-30', partial: true, door: null },
    {
      day: '2026-12-02',
      partial: false,
      door: 'U529Z1P>U1074Z2P@20261202T090121Z',
    },
  ],
};

describe('dayLandingMs', () => {
  it('30 Nov lands at or after first_ts, never before (no LIVE bounce)', () => {
    const ms = dayLandingMs('2026-11-30', index);
    expect(ms).not.toBeNull();
    const first = parseIsoMs(index.first_ts);
    expect(ms!).toBeGreaterThanOrEqual(first);
    // Floor of first would be before first — landing must not use that.
    expect(snapTo5Min(first)).toBeLessThan(first);
    expect(ms!).toBe(ceilTo5Min(first));
  });

  it('door day lands near the door detect time', () => {
    const ms = dayLandingMs('2026-12-02', index);
    const door = parseDoorDetectMs(index.days[1]!.door);
    expect(door).not.toBeNull();
    expect(ms).toBe(snapTo5Min(door!));
  });
});

describe('ceilTo5Min', () => {
  it('raises mid-bin first_ts to the next 5-min mark', () => {
    const first = parseIsoMs('2026-11-30T10:25:22+00:00');
    expect(ceilTo5Min(first)).toBe(
      parseIsoMs('2026-11-30T10:30:00+00:00'),
    );
  });
});
