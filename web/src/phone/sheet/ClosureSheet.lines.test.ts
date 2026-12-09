import { describe, expect, it } from 'vitest';

import { linesChipLabel, queueStuckLabel } from '../../map/queueDraw';

describe('what-if queue copy', () => {
  it('formats line chips as Lines A · B', () => {
    expect(linesChipLabel(['11', '13'])).toBe('Lines 11 · 13');
  });

  it('formats the map stuck label', () => {
    expect(queueStuckLabel(7, 245)).toBe('7 trams stuck · 245 m');
  });
});
