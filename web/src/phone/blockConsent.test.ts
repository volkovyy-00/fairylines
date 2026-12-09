import { describe, expect, it } from 'vitest';

import { blockConsentLabel, type PendingBlock } from './blockConsent';
import type { Topology } from './mapTypes';

const topo: Topology = {
  stops: [
    {
      id: 'U1',
      name: 'Palmovka',
      area_key: 'area:U1',
      lat: 50.1,
      lon: 14.4,
    },
  ],
  edges: [
    {
      id: 'U1>U2',
      from: 'U1',
      to: 'U2',
      from_name: 'Palmovka',
      to_name: 'Krejcárek',
      lines: ['3'],
    },
  ],
};

describe('blockConsentLabel', () => {
  it('uses human stop names for an edge', () => {
    const pending: PendingBlock = { kind: 'edge', key: 'U1>U2' };
    expect(blockConsentLabel(pending, topo)).toBe('Palmovka → Krejcárek');
  });

  it('falls back to edge codes when topology has no names', () => {
    const pending: PendingBlock = { kind: 'edge', key: 'UA>UB' };
    expect(blockConsentLabel(pending, null)).toBe('UA → UB');
  });

  it('uses the stop area name', () => {
    const pending: PendingBlock = { kind: 'stop_area', key: 'area:U1' };
    expect(blockConsentLabel(pending, topo)).toBe('Palmovka');
  });

  it('falls back to the area code without the area: prefix', () => {
    const pending: PendingBlock = { kind: 'stop_area', key: 'area:U580Z1P' };
    expect(blockConsentLabel(pending, null)).toBe('U580Z1P');
  });
});
