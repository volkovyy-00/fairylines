import { describe, expect, it } from 'vitest';
import {
  biggestJamLabel,
  buildBlownMarks,
  lastPragueDays,
  pragueDayKey,
} from './blownMarks';

describe('blownMarks', () => {
  it('formats Biggest jam label from jam detect time (Prague)', () => {
    // 2026-12-02T09:04:00Z = 10:04 Prague in December
    expect(biggestJamLabel('2026-12-02T10:04:00+01:00')).toBe(
      'Biggest jam · 2 Dec 10:04',
    );
  });

  it('aggregates last 10 days by edge; size = jam count', () => {
    const now = new Date('2026-12-09T12:00:00+01:00');
    const marks = buildBlownMarks(
      [
        {
          jam_id: 'A>B@20261202T090400Z',
          edge: 'A>B',
          t_detect: '2026-12-02T10:04:00+01:00',
        },
        {
          jam_id: 'A>B@20261205T120000Z',
          edge: 'A>B',
          t_detect: '2026-12-05T13:00:00+01:00',
        },
        {
          jam_id: 'C>D@20261208T080000Z',
          edge: 'C>D',
          t_detect: '2026-12-08T09:00:00+01:00',
        },
        // outside window (20 Nov)
        {
          jam_id: 'E>F@20261120T080000Z',
          edge: 'E>F',
          t_detect: '2026-11-20T09:00:00+01:00',
        },
      ],
      {
        now,
        featuredJamId: 'A>B@20261202T090400Z',
        featuredTDetect: '2026-12-02T10:04:00+01:00',
      },
    );

    const ab = marks.find((m) => m.edge === 'A>B');
    const cd = marks.find((m) => m.edge === 'C>D');
    expect(ab?.count).toBe(2);
    expect(ab?.featured).toBe(true);
    expect(ab?.jam_id).toBe('A>B@20261202T090400Z');
    expect(ab?.label).toBe('Biggest jam · 2 Dec 10:04');
    expect(cd?.count).toBe(1);
    expect(cd?.featured).toBe(false);
    expect(cd?.label).toBeNull();
    expect(marks.some((m) => m.edge === 'E>F')).toBe(false);
  });

  it('uses most recent jam as click target when not featured', () => {
    const now = new Date('2026-12-09T12:00:00+01:00');
    const marks = buildBlownMarks(
      [
        {
          jam_id: 'X>Y@20261201T100000Z',
          edge: 'X>Y',
          t_detect: '2026-12-01T11:00:00+01:00',
        },
        {
          jam_id: 'X>Y@20261207T100000Z',
          edge: 'X>Y',
          t_detect: '2026-12-07T11:00:00+01:00',
        },
      ],
      { now, featuredJamId: null },
    );
    expect(marks).toHaveLength(1);
    expect(marks[0]!.jam_id).toBe('X>Y@20261207T100000Z');
    expect(marks[0]!.count).toBe(2);
  });

  it('lastPragueDays covers ten calendar days ending today', () => {
    const days = lastPragueDays(new Date('2026-12-09T15:00:00+01:00'), 10);
    expect(days.has('2026-12-09')).toBe(true);
    expect(days.has('2026-11-30')).toBe(true);
    expect(days.has('2026-11-29')).toBe(false);
    expect(pragueDayKey('2026-12-02T10:04:00+01:00')).toBe('2026-12-02');
  });
});
