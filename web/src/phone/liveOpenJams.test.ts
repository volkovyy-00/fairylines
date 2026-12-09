import { describe, expect, it } from 'vitest';
import { isOpenJam } from './format';
import { liveOpenJams, liveToMapJams, normalizeIncidents } from './mapBridge';
import type { LiveIncidents, LiveJam } from './types';

function jam(partial: Partial<LiveJam> & Pick<LiveJam, 'jam_id' | 'state'>): LiveJam {
  return {
    edge: partial.edge ?? 'A>B',
    from_name: partial.from_name ?? 'Palmovka',
    to_name: partial.to_name ?? 'Invalidovna',
    lat: partial.lat ?? 50.08,
    lon: partial.lon ?? 14.42,
    area_name: partial.area_name ?? 'Palmovka',
    members: partial.members ?? ['service-0-1'],
    n_queued: partial.n_queued ?? 2,
    lines: partial.lines ?? ['3'],
    severity: partial.severity ?? 'major',
    severity_score: partial.severity_score ?? 10,
    part_of: partial.part_of ?? null,
    kind: partial.kind ?? null,
    mode: partial.mode ?? 'live',
    incident_id: partial.incident_id ?? null,
    t_start: partial.t_start ?? '2026-12-09T15:00:00+01:00',
    t_detect: partial.t_detect ?? '2026-12-09T15:00:00+01:00',
    t_clear: partial.t_clear ?? null,
    ...partial,
  };
}

describe('isOpenJam / liveOpenJams', () => {
  it('treats INCIDENT GROWING CLEARING as open; CLEARED as closed', () => {
    expect(isOpenJam('INCIDENT')).toBe(true);
    expect(isOpenJam('GROWING')).toBe(true);
    expect(isOpenJam('CLEARING')).toBe(true);
    expect(isOpenJam('CLEARED')).toBe(false);
    expect(isOpenJam('')).toBe(false);
  });

  it('LIVE map filter keeps open jams and drops CLEARED', () => {
    const rows = [
      jam({ jam_id: 'open-1', state: 'INCIDENT' }),
      jam({ jam_id: 'cleared-1', state: 'CLEARED', t_clear: '2026-12-09T15:10:00+01:00' }),
      jam({ jam_id: 'clearing-1', state: 'CLEARING' }),
      jam({
        jam_id: 'depot',
        state: 'INCIDENT',
        from_name: 'Depo Hostivař',
        to_name: 'Depo Hostivař',
      }),
    ];
    const open = liveOpenJams(rows);
    expect(open.map((j) => j.jam_id)).toEqual(['open-1', 'clearing-1']);
    const maps = liveToMapJams(rows);
    expect(maps.map((m) => m.jam_id)).toEqual(['open-1', 'clearing-1']);
    expect(maps.find((m) => m.jam_id === 'clearing-1')!.state).toBe('clearing');
    expect(maps.find((m) => m.jam_id === 'open-1')!.state).toBe('open');
  });
});

describe('normalizeIncidents', () => {
  const topo = {
    stops: [],
    edges: [
      { id: 'U1Z1P>U2Z1P', from: 'U1Z1P', to: 'U2Z1P', from_name: 'Otakarova', to_name: 'Nádraží Vršovice' },
      { id: 'U2Z1P>U2Z2P', from: 'U2Z1P', to: 'U2Z2P', from_name: 'Nádraží Vršovice', to_name: 'Nádraží Vršovice' },
      { id: 'U9Z1P>U3Z1P', from: 'U9Z1P', to: 'U3Z1P', from_name: 'Depo Hostivař', to_name: 'Na Homoli' },
    ],
  } as unknown as Parameters<typeof normalizeIncidents>[1];
  const raw = (jams: LiveJam[]) =>
    ({ ts: '2026-12-09T18:00:00+01:00', jams, no_signal: [], tram_flags: [] }) as unknown as LiveIncidents;
  const coded = (id: string, edge: string) => {
    const [from, to] = edge.split('>');
    return jam({ jam_id: id, state: 'INCIDENT', edge, from_name: from, to_name: to, area_name: from });
  };

  it('resolves stop codes to topology names', () => {
    const out = normalizeIncidents(raw([coded('j1', 'U1Z1P>U2Z1P')]), topo);
    expect(out.jams).toHaveLength(1);
    expect(out.jams[0]).toMatchObject({
      from_name: 'Otakarova',
      to_name: 'Nádraží Vršovice',
      area_name: 'Otakarova',
    });
  });

  it('drops same-stop and depot jams for every consumer', () => {
    const out = normalizeIncidents(
      raw([
        coded('same', 'U2Z1P>U2Z2P'),
        coded('depot', 'U9Z1P>U3Z1P'),
        coded('ok', 'U1Z1P>U2Z1P'),
      ]),
      topo,
    );
    expect(out.jams.map((j) => j.jam_id)).toEqual(['ok']);
    expect(liveToMapJams(out.jams).map((j) => j.jam_id)).toEqual(['ok']);
  });

  it('keeps unresolved jams until topology loads', () => {
    const out = normalizeIncidents(raw([coded('j1', 'U1Z1P>U2Z1P')]), null);
    expect(out.jams).toHaveLength(1);
  });
});
