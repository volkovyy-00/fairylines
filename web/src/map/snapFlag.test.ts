import { describe, expect, it } from 'vitest';

import { SNAP_TRAMS_DEFAULT, snapTramsEnabled } from './snapFlag';

describe('snapTramsEnabled', () => {
  it('defaults ON when snap param absent', () => {
    expect(SNAP_TRAMS_DEFAULT).toBe(true);
    expect(snapTramsEnabled('')).toBe(true);
    expect(snapTramsEnabled('?t=20261202T1004')).toBe(true);
  });

  it('turns OFF for snap=0 / off / false / no', () => {
    expect(snapTramsEnabled('?snap=0')).toBe(false);
    expect(snapTramsEnabled('?snap=off')).toBe(false);
    expect(snapTramsEnabled('?snap=false')).toBe(false);
    expect(snapTramsEnabled('?snap=no')).toBe(false);
  });

  it('stays ON for snap=1 / on / true', () => {
    expect(snapTramsEnabled('?snap=1')).toBe(true);
    expect(snapTramsEnabled('?snap=on')).toBe(true);
    expect(snapTramsEnabled('?snap=true')).toBe(true);
  });
});
