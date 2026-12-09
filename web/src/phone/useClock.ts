/** React binding to web/src/data/clock.ts (sole URL key reader/writer). */

import { useCallback, useEffect, useState } from 'react';
import {
  readClock,
  subscribeClock,
  writeClock,
  type ClockPatch,
  type ClockState,
} from '../data/clock';

export function useClock(): {
  state: ClockState;
  set: (patch: ClockPatch) => void;
} {
  const [state, setState] = useState<ClockState>(() => readClock());
  useEffect(() => subscribeClock(setState), []);
  const set = useCallback((patch: ClockPatch) => {
    setState(writeClock(patch));
  }, []);
  return { state, set };
}
