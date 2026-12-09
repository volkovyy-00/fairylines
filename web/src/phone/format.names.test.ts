import { describe, expect, it } from 'vitest';

import {
  forecastMadeAtLabel,
  humanEdgeLabel,
  humanStopLabel,
  looksLikeStopCode,
} from './format';

describe('human stop labels', () => {
  it('detects Golemio stop codes', () => {
    expect(looksLikeStopCode('U272Z1P')).toBe(true);
    expect(looksLikeStopCode('area:U580Z1P')).toBe(true);
    expect(looksLikeStopCode('U580')).toBe(true);
    expect(looksLikeStopCode('Palmovka')).toBe(false);
  });

  it('never returns a stop code', () => {
    expect(humanStopLabel('U272Z1P')).toBe('This stop');
    expect(humanStopLabel('area:U580Z1P')).toBe('This stop');
    expect(humanStopLabel('Palmovka')).toBe('Palmovka');
  });

  it('builds edge titles without codes', () => {
    expect(humanEdgeLabel('U1Z1P', 'U2Z1P')).toBe('This track');
    expect(humanEdgeLabel('Palmovka', 'Krejcárek')).toBe('Palmovka → Krejcárek');
  });

  it('formats forecast asof without MODELLED or raw ISO', () => {
    expect(forecastMadeAtLabel('2026-12-02T09:04:00.000Z')).toBe(
      'Forecast made at 10:04, 2 Dec',
    );
    expect(forecastMadeAtLabel('20261202T1004')).toBe(
      'Forecast made at 10:04, 2 Dec',
    );
  });
});
