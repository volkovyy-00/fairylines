import { describe, expect, it } from 'vitest';

import { decodeLiveFile } from './api';
import { LIVE_FIELDS } from './types';
import { isTram } from './vehicleState';

describe('decodeLiveFile', () => {
  it('expands columnar wire rows into LiveVehicle objects', () => {
    const file = decodeLiveFile({
      ts: '2026-12-09T11:54:27+01:00',
      mode: 'LIVE',
      fields: [...LIVE_FIELDS],
      v: [
        ['service-0-9170', 'L3', '3_81_260831', 50.07, 14.41, 8.0, 91, 1796813796],
        ['metro-C-6-6', 'L993', '993_7960_260831', 50.08, 14.43, 205.0, -19, 1796813661],
      ],
    });
    expect(file.v).toHaveLength(2);
    expect(file.v[0]).toEqual({
      vehicle_id: 'service-0-9170',
      route_id: 'L3',
      trip_id: '3_81_260831',
      lat: 50.07,
      lon: 14.41,
      bearing: 8.0,
      delay_s: 91,
      fix_ts: 1796813796,
    });
    expect(isTram(file.v[0]!.vehicle_id)).toBe(true);
    expect(isTram(file.v[1]!.vehicle_id)).toBe(false);
    expect(file.v.filter((v) => isTram(v.vehicle_id))).toHaveLength(1);
  });

  it('does not throw when isTram sees a missing id (pre-decode guard)', () => {
    expect(isTram(undefined)).toBe(false);
    expect(isTram(null)).toBe(false);
  });
});
