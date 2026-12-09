/**
 * Adapter over L1's web/src/data/clock.ts (sole URL key owner).
 * L9 mounts L10 with this surface or the raw clock module.
 */

import {
  clearToLive,
  readClock,
  subscribeClock,
  writeClock,
  type ClockState as DataClockState,
  type ReplaySpeed as DataReplaySpeed,
} from '../data/clock';

import type { ReplaySpeed } from './types';

export type { DataClockState as ClockState };

export type ClockApi = {
  get(): DataClockState;
  set(patch: Partial<DataClockState>): void;
  subscribe(listener: (state: DataClockState) => void): () => void;
  /**
   * Return to LIVE: clear t, jam, x, block, min (L9 back-to-live contract).
   * Mode handoff only — sheet/map overlays stay L9's job.
   */
  clearReplay(): void;
};

/** Default clock wired to the page URL. */
export const pageClock: ClockApi = {
  get: () => readClock(),
  set: (patch) => {
    writeClock(patch);
  },
  subscribe: (listener) => subscribeClock(listener),
  clearReplay: () => {
    clearToLive();
  },
};

/** Normalize speed; URL may omit `x` (treat as 1x). */
export function asReplaySpeed(v: DataReplaySpeed | null | undefined | unknown): ReplaySpeed {
  if (v === 10 || v === '10') return 10;
  if (v === 60 || v === '60') return 60;
  return 1;
}
