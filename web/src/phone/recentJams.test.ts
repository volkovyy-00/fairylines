import { describe, expect, it } from 'vitest';
import type { Topology } from './mapTypes';
import {
  formatStuckLabel,
  historyLoadStatus,
  pickRecentJams,
  resolveJamStopNames,
  seeAllRewinderLabel,
} from './recentJams';
import type { HistoryJamMark } from './types';

function mark(
  partial: Partial<HistoryJamMark> &
    Pick<HistoryJamMark, 'jam_id' | 'edge' | 't_detect'>,
): HistoryJamMark {
  return {
    from_name: partial.from_name ?? 'U1Z1P',
    to_name: partial.to_name ?? 'U2Z1P',
    t_start: partial.t_start ?? partial.t_detect,
    t_clear: partial.t_clear ?? null,
    n_queued: partial.n_queued ?? 2,
    lines: partial.lines ?? ['3'],
    severity: partial.severity ?? 'major',
    severity_score: partial.severity_score ?? 10,
    part_of: partial.part_of ?? null,
    kind: partial.kind ?? 'replayed_detection',
    area_name: partial.area_name ?? partial.from_name ?? 'U1Z1P',
    ...partial,
  };
}

const topo: Topology = {
  stops: [
    {
      id: 'U272Z1P',
      name: 'Divadlo pod Palmovkou',
      area_key: 'area:U272',
      lat: 0,
      lon: 0,
    },
    {
      id: 'U529Z1P',
      name: 'Palmovka',
      area_key: 'area:U529',
      lat: 0,
      lon: 0,
    },
  ],
  edges: [
    {
      id: 'U272Z1P>U529Z1P',
      from: 'U272Z1P',
      to: 'U529Z1P',
      from_name: 'Divadlo pod Palmovkou',
      to_name: 'Palmovka',
      lines: ['24'],
    },
  ],
};

describe('recentJams', () => {
  it('pickRecentJams sorts newest first and caps at 5', () => {
    const jams = [
      mark({
        jam_id: 'a',
        edge: 'U1>U2',
        t_detect: '2026-12-01T10:00:00+01:00',
        n_queued: 1,
      }),
      mark({
        jam_id: 'b',
        edge: 'U3>U4',
        t_detect: '2026-12-08T22:00:00+01:00',
        n_queued: 3,
      }),
      mark({
        jam_id: 'c',
        edge: 'U5>U6',
        t_detect: '2026-12-05T12:00:00+01:00',
        n_queued: 2,
      }),
      mark({
        jam_id: 'd',
        edge: 'U7>U8',
        t_detect: '2026-12-07T09:00:00+01:00',
        n_queued: 4,
      }),
      mark({
        jam_id: 'e',
        edge: 'U9>U10',
        t_detect: '2026-12-06T08:00:00+01:00',
        n_queued: 1,
      }),
      mark({
        jam_id: 'f',
        edge: 'U11>U12',
        t_detect: '2026-12-04T08:00:00+01:00',
        n_queued: 1,
      }),
    ];
    const rows = pickRecentJams(jams, 5, null);
    expect(rows.map((r) => r.jam_id)).toEqual(['b', 'd', 'e', 'c', 'f']);
    expect(rows[0]!.whenLabel).toBe('8 Dec 22:00');
    expect(rows[0]!.stuckLabel).toBe('3 trams stuck');
  });

  it('resolveJamStopNames uses topology edge names', () => {
    const names = resolveJamStopNames(
      {
        edge: 'U272Z1P>U529Z1P',
        from_name: 'U272Z1P',
        to_name: 'U529Z1P',
      },
      topo,
    );
    expect(names).toEqual({
      from_name: 'Divadlo pod Palmovkou',
      to_name: 'Palmovka',
    });
  });

  it('seeAllRewinderLabel uses real stats count', () => {
    expect(seeAllRewinderLabel(60)).toBe('See all 60 in the rewinder');
    expect(seeAllRewinderLabel(null)).toBe('See all in the rewinder');
  });

  it('formatStuckLabel singular/plural', () => {
    expect(formatStuckLabel(1)).toBe('1 tram stuck');
    expect(formatStuckLabel(0)).toBe('0 trams stuck');
  });

  it('historyLoadStatus unblocks when phone history is ready or errored', () => {
    expect(
      historyLoadStatus({
        indexReady: false,
        error: null,
        phoneHistoryReady: false,
      }),
    ).toBe('History loading…');
    expect(
      historyLoadStatus({
        indexReady: false,
        error: 'boom',
        phoneHistoryReady: false,
      }),
    ).toBe('History unavailable');
    expect(
      historyLoadStatus({
        indexReady: false,
        error: null,
        phoneHistoryReady: true,
      }),
    ).toBeNull();
    expect(
      historyLoadStatus({
        indexReady: true,
        error: null,
        phoneHistoryReady: false,
      }),
    ).toBeNull();
  });
});
