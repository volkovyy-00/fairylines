import { describe, expect, it } from 'vitest';
import {
  observedStuckCount,
  pickObservedMinute,
} from './observedAt';
import type { ObservedMinute } from './types';

const featuredObserved: ObservedMinute[] = [
  {
    ts: '2026-12-02T10:04:53+01:00',
    n_queued: 2,
    vehicles: ['service-0-9136', 'service-0-9168', 'service-0-9137'],
    lines: ['24', '3', '30'],
  },
  {
    ts: '2026-12-02T10:05:51+01:00',
    n_queued: 3,
    vehicles: ['a', 'b', 'c', 'd'],
    lines: ['24', '3'],
  },
  {
    ts: '2026-12-02T10:36:20+01:00',
    n_queued: 0,
    vehicles: ['service-0-8537'],
    lines: ['24'],
  },
];

describe('pickObservedMinute', () => {
  it('returns null for empty observed', () => {
    expect(pickObservedMinute([], Date.parse('2026-12-02T10:04:00+01:00'))).toBeNull();
  });

  it('uses first sample when handle is featured t_detect (before first tick)', () => {
    const handle = Date.parse('2026-12-02T10:04:00+01:00');
    const obs = pickObservedMinute(featuredObserved, handle);
    expect(obs?.n_queued).toBe(2);
    expect(obs?.vehicles).toHaveLength(3);
  });

  it('does not use clearing tail when handle is at detect', () => {
    const handle = Date.parse('2026-12-02T10:04:00+01:00');
    const last = featuredObserved.at(-1)!;
    expect(last.n_queued).toBe(0);
    const obs = pickObservedMinute(featuredObserved, handle);
    expect(obs).not.toBe(last);
    expect(observedStuckCount(obs)).toBe(2);
  });

  it('picks peak minute when handle is there', () => {
    const handle = Date.parse('2026-12-02T10:05:51+01:00');
    const obs = pickObservedMinute(featuredObserved, handle);
    expect(obs?.n_queued).toBe(3);
  });

  it('allows clearing minute only when handle reaches it', () => {
    const handle = Date.parse('2026-12-02T10:36:20+01:00');
    const obs = pickObservedMinute(featuredObserved, handle);
    expect(obs?.n_queued).toBe(0);
    expect(observedStuckCount(obs)).toBe(1);
  });
});

describe('observedStuckCount', () => {
  it('prefers n_queued when positive', () => {
    expect(
      observedStuckCount({
        ts: 'x',
        n_queued: 2,
        vehicles: ['a', 'b', 'c'],
        lines: [],
      }),
    ).toBe(2);
  });
});
