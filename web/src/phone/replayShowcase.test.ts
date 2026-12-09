import { describe, expect, it } from 'vitest';
import {
  demoReplayLabel,
  demoReplayStartMs,
  jamOpenedToast,
  newlyClearedJamIds,
  newlyOpenedJamIds,
  replayJamsToMapJams,
} from './replayShowcase';
import type { JamFile } from './types';

const featuredStart = Date.parse('2026-12-02T10:04:00+01:00');

describe('replayShowcase', () => {
  it('derives demo start ~14 min before featured and labels the jam day', () => {
    const start = demoReplayStartMs(featuredStart);
    expect(start).toBe(Date.parse('2026-12-02T09:50:00+01:00'));
    expect(demoReplayLabel(start)).toBe('Watch the 2 Dec jam build up');
  });

  it('formats jam opened toast with human names', () => {
    expect(
      jamOpenedToast(
        {
          edge: 'A>B',
          from_name: 'Divadlo pod Palmovkou',
          to_name: 'Palmovka',
          n_queued: 3,
        },
        null,
      ),
    ).toBe('Jam opened · Divadlo pod Palmovkou → Palmovka · 3 trams');
    expect(
      jamOpenedToast(
        {
          edge: 'A>B',
          from_name: 'X',
          to_name: 'Y',
          n_queued: 1,
        },
        null,
      ),
    ).toBe('Jam opened · X → Y · 1 tram');
  });

  it('detects newly opened and cleared jams across the handle', () => {
    const jams = [
      {
        jam_id: 'A>B@1',
        edge: 'A>B',
        from_name: 'A',
        to_name: 'B',
        t_start: '2026-12-02T10:04:00+01:00',
        t_detect: '2026-12-02T10:04:00+01:00',
        t_clear: '2026-12-02T10:36:00+01:00',
        n_queued: 3,
      },
      {
        jam_id: 'C>D@1',
        edge: 'C>D',
        from_name: 'C',
        to_name: 'D',
        t_start: '2026-12-02T10:15:00+01:00',
        t_detect: '2026-12-02T10:15:00+01:00',
        t_clear: null,
        n_queued: 1,
      },
    ];
    const before = Date.parse('2026-12-02T10:03:00+01:00');
    const atFirst = Date.parse('2026-12-02T10:04:30+01:00');
    const atSecond = Date.parse('2026-12-02T10:15:30+01:00');
    const afterClear = Date.parse('2026-12-02T10:37:00+01:00');

    expect(newlyOpenedJamIds(jams, before, atFirst)).toEqual(['A>B@1']);
    expect(newlyOpenedJamIds(jams, atFirst, atSecond)).toEqual(['C>D@1']);
    expect(newlyClearedJamIds(jams, atSecond, afterClear)).toEqual(['A>B@1']);
  });

  it('builds map jams with observed members at the handle', () => {
    const active = [
      {
        jam_id: 'A>B@1',
        edge: 'A>B',
        from_name: 'A',
        to_name: 'B',
        t_start: '2026-12-02T10:04:00+01:00',
        t_detect: '2026-12-02T10:04:00+01:00',
        t_clear: null,
        n_queued: 2,
        severity: 'major' as const,
        lat: 50.1,
        lon: 14.4,
      },
    ];
    const file = {
      jam_id: 'A>B@1',
      jam_key: 'A>B',
      from_name: 'A',
      to_name: 'B',
      lat: 50.1,
      lon: 14.4,
      severity: { level: 'major', score: 2 },
      area: { name: 'A', jam_ids: ['A>B@1'], trams_n: 2, lines: ['3'] },
      observed: [
        {
          ts: '2026-12-02T10:04:00+01:00',
          n_queued: 2,
          vehicles: ['v1', 'v2'],
          lines: ['3'],
        },
        {
          ts: '2026-12-02T10:20:00+01:00',
          n_queued: 0,
          vehicles: [],
          lines: [],
        },
      ],
    } as unknown as JamFile;
    const files = new Map([['A>B@1', file]]);
    const at = Date.parse('2026-12-02T10:05:00+01:00');
    const maps = replayJamsToMapJams(active, active, files, at);
    expect(maps).toHaveLength(1);
    expect(maps[0]!.member_ids).toEqual(['v1', 'v2']);
    expect(maps[0]!.state).toBe('open');
  });
});
