import { describe, expect, it } from 'vitest';
import {
  buildReplayBulbs,
  jamActiveAt,
  jamTimeMs,
  lastPragueDays,
  noJamStatusLine,
  pragueDayKey,
  replayBiggestJamLabel,
} from './blownMarks';

describe('blownMarks (replay active bulbs)', () => {
  it('formats Replay biggest jam label from detect time (Prague)', () => {
    expect(replayBiggestJamLabel('2026-12-02T10:04:00+01:00')).toBe(
      'Replay biggest jam · 2 Dec 10:04',
    );
  });

  it('parses ISO and epoch-second clears', () => {
    expect(jamTimeMs('2026-12-02T10:04:00+01:00')).toBe(
      Date.parse('2026-12-02T10:04:00+01:00'),
    );
    expect(jamTimeMs(1796204211)).toBe(1796204211 * 1000);
    expect(jamTimeMs('1796204211')).toBe(1796204211 * 1000);
  });

  it('jamActiveAt is half-open [t_start, t_clear)', () => {
    const jam = {
      t_start: '2026-12-02T10:04:00+01:00',
      t_clear: '2026-12-02T10:36:51+01:00',
    };
    const start = Date.parse(jam.t_start);
    const clear = Date.parse(jam.t_clear);
    expect(jamActiveAt(jam, start)).toBe(true);
    expect(jamActiveAt(jam, start + 60_000)).toBe(true);
    expect(jamActiveAt(jam, clear)).toBe(false);
    expect(jamActiveAt(jam, start - 1)).toBe(false);
    expect(jamActiveAt({ t_start: jam.t_start, t_clear: null }, clear + 1)).toBe(
      true,
    );
  });

  it('buildReplayBulbs keeps only jams open at the replayed instant', () => {
    const at = Date.parse('2026-12-02T10:10:00+01:00');
    const marks = buildReplayBulbs(
      [
        {
          jam_id: 'A>B@20261202T090400Z',
          edge: 'A>B',
          t_start: '2026-12-02T10:04:00+01:00',
          t_detect: '2026-12-02T10:04:00+01:00',
          t_clear: 1796204211, // ~10:36 Prague
        },
        {
          jam_id: 'C>D@20261202T120000Z',
          edge: 'C>D',
          t_start: '2026-12-02T12:00:00+01:00',
          t_detect: '2026-12-02T12:00:00+01:00',
          t_clear: null,
        },
        {
          jam_id: 'E>F@20261201T080000Z',
          edge: 'E>F',
          t_start: '2026-12-01T09:00:00+01:00',
          t_detect: '2026-12-01T09:00:00+01:00',
          t_clear: '2026-12-01T10:00:00+01:00',
        },
      ],
      at,
    );
    expect(marks.map((m) => m.jam_id)).toEqual(['A>B@20261202T090400Z']);
    expect(marks[0]!.featured).toBe(false);
    expect(marks[0]!.label).toBeNull();
  });

  it('noJamStatusLine uses real stats count', () => {
    expect(noJamStatusLine(60)).toBe(
      'No tram jam right now · 60 jams in the last 10 days',
    );
    expect(noJamStatusLine(null)).toBe('No tram jam right now');
  });

  it('lastPragueDays covers ten calendar days ending today', () => {
    const days = lastPragueDays(new Date('2026-12-09T15:00:00+01:00'), 10);
    expect(days.has('2026-12-09')).toBe(true);
    expect(days.has('2026-11-30')).toBe(true);
    expect(days.has('2026-11-29')).toBe(false);
    expect(pragueDayKey('2026-12-02T10:04:00+01:00')).toBe('2026-12-02');
  });
});
