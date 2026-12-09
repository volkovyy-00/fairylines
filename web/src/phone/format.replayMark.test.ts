import { describe, expect, it } from 'vitest';

import { fmtReplayMark } from './format';

describe('fmtReplayMark', () => {
  it('formats compact URL t as Prague wall time (not wall-clock today)', () => {
    expect(fmtReplayMark('20261130T1145')).toEqual({
      day: '30 Nov',
      hm: '11:45',
    });
    expect(fmtReplayMark('20261202T090400')).toEqual({
      day: '2 Dec',
      hm: '09:04',
    });
  });

  it('formats ISO via Prague offset', () => {
    // 2026-11-30T10:45:00Z = 11:45 Prague (+01)
    expect(fmtReplayMark('2026-11-30T10:45:00.000Z')).toEqual({
      day: '30 Nov',
      hm: '11:45',
    });
  });

  it('rejects garbage', () => {
    expect(fmtReplayMark('')).toBeNull();
    expect(fmtReplayMark('not-a-mark')).toBeNull();
  });
});
