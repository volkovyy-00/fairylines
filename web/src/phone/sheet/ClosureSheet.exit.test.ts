import { describe, expect, it } from 'vitest';

import { closureExitLabel } from './ClosureSheet';

describe('closureExitLabel', () => {
  it('uses Exit what-if while the block is active', () => {
    expect(closureExitLabel(false)).toBe('Exit what-if');
  });

  it('uses Back to live map after the block has ended', () => {
    expect(closureExitLabel(true)).toBe('Back to live map');
  });
});
