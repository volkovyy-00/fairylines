import { describe, expect, it } from 'vitest';
import { fmtCompactCount, fmtCount } from './format';

describe('fmtCount / fmtCompactCount', () => {
  it('groups snapshot-scale counts', () => {
    expect(fmtCount(68915)).toBe('68,915');
    expect(fmtCount(0)).toBe('0');
  });

  it('compacts million-scale position totals', () => {
    expect(fmtCompactCount(36668793)).toBe('36.7M');
    expect(fmtCompactCount(1_000_000)).toBe('1M');
    expect(fmtCompactCount(999)).toBe('999');
  });
});
