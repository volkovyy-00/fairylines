import { describe, expect, it } from 'vitest';

import { statusBadgeText } from './StatusBadge';

describe('statusBadgeText REPLAY time', () => {
  it('shows the replayed compact mark, not today', () => {
    const text = statusBadgeText({
      mode: 'REPLAY',
      ageS: 5,
      replayTs: '20261130T1100',
      speed: 60,
    });
    expect(text).toBe('REPLAY · 30 Nov 11:00 · 60×');
    expect(text).not.toMatch(/\b9 Dec\b/);
  });

  it('shows featured 2 Dec 10:04 from compact t', () => {
    expect(
      statusBadgeText({
        mode: 'REPLAY',
        ageS: 0,
        replayTs: '20261202T1004',
        speed: 60,
      }),
    ).toBe('REPLAY · 2 Dec 10:04 · 60×');
  });

  it('shows WHAT-IF simulation label', () => {
    expect(
      statusBadgeText({ mode: 'WHAT-IF', ageS: 0 }),
    ).toBe('WHAT-IF · simulation');
  });
});
