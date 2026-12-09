/**
 * App mode source of truth + clean return to LIVE (UX P1#2 / #3).
 */

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import {
  appMode,
  clearToLive,
  formatClockSearch,
  liveClockState,
  readClock,
  writeClock,
  type ClockState,
} from './clock';

describe('appMode', () => {
  it('is LIVE with an empty clock', () => {
    expect(appMode(liveClockState())).toBe('LIVE');
  });

  it('is REPLAY when t is set', () => {
    const s: ClockState = {
      ...liveClockState(),
      t: '20261130T1100',
      x: 60,
      jam: 'U1>U2@20261130T110000Z',
    };
    expect(appMode(s)).toBe('REPLAY');
  });

  it('is WHAT-IF when block is set (wins over t)', () => {
    const s: ClockState = {
      ...liveClockState(),
      t: '20261130T1100',
      block: 'area:U580Z1P',
      min: 30,
    };
    expect(appMode(s)).toBe('WHAT-IF');
  });
});

describe('formatClockSearch / liveClockState', () => {
  it('builds an empty search for a clean live clock', () => {
    expect(formatClockSearch(liveClockState())).toBe('');
  });

  it('includes t, jam, x for a replay URL', () => {
    expect(
      formatClockSearch({
        t: '20261130T1100',
        jam: 'A>B@20261130T110000Z',
        x: 10,
        block: null,
        min: null,
      }),
    ).toBe('?t=20261130T1100&jam=A%3EB%4020261130T110000Z&x=10');
  });
});

describe('clearToLive', () => {
  beforeEach(() => {
    const loc = {
      pathname: '/',
      search: '?t=20261130T1100&jam=A%3EB%40x&x=60&block=area%3AU1&min=30',
      hash: '',
    };
    vi.stubGlobal('window', {
      location: loc,
      history: {
        state: null,
        replaceState: (_s: unknown, _t: string, url: string) => {
          const u = new URL(url, 'http://localhost');
          loc.pathname = u.pathname;
          loc.search = u.search;
          loc.hash = u.hash;
        },
        pushState: () => undefined,
      },
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('clears t, jam, x, block, min and returns LIVE', () => {
    const before = readClock();
    expect(appMode(before)).toBe('WHAT-IF');
    expect(before.t).toBe('20261130T1100');
    expect(before.x).toBe(60);
    expect(before.jam).toContain('A>B');
    expect(before.block).toBe('area:U1');

    const after = clearToLive();
    expect(after).toEqual(liveClockState());
    expect(appMode(after)).toBe('LIVE');
    expect(window.location.search).toBe('');
    expect(formatClockSearch(after)).toBe('');
  });

  it('writeClock can return to live the same way', () => {
    writeClock({
      t: '20261202T0904',
      jam: 'U272Z1P>U529Z1P@20261202T090400Z',
      x: 60,
      block: null,
      min: null,
    });
    expect(appMode(readClock())).toBe('REPLAY');
    clearToLive();
    expect(appMode(readClock())).toBe('LIVE');
    expect(readClock().jam).toBeNull();
    expect(readClock().x).toBeNull();
    expect(window.location.search).toBe('');
  });
});
