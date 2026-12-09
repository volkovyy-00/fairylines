import { describe, expect, it } from 'vitest';
import { isDepotStopName, isHiddenJam } from './format';

describe('isHiddenJam', () => {
  it('hides self-loop depot titles', () => {
    expect(
      isHiddenJam({ from_name: 'Depo Hostivař', to_name: 'Depo Hostivař' }),
    ).toBe(true);
  });

  it('hides any jam touching a depot stop', () => {
    expect(isDepotStopName('Depo Hostivař')).toBe(true);
    expect(
      isHiddenJam({ from_name: 'Depo Hostivař', to_name: 'Černokostelecká' }),
    ).toBe(true);
  });

  it('keeps normal A → B jams', () => {
    expect(
      isHiddenJam({ from_name: 'Palmovka', to_name: 'Invalidovna' }),
    ).toBe(false);
  });
});
