/**
 * Replay player: 1x / 10x / 60x over 10 s chunk steps with prefetch.
 * At live edge → calls onLiveEdge (app returns to LIVE).
 */

import { chunkKeyFor, decodeChunkAt, nextStepMs, prefetchKeys } from './chunk';
import { fetchChunkCached } from './fetch';
import { honestyForMoment, isAtOrPastLiveEdge, skipGapForward } from './gaps';
import type { Gap, ReplaySpeed, ReplayVehicle } from './types';

export type PlayerFrame = {
  ms: number;
  vehicles: ReplayVehicle[];
  honesty: string | null;
  honestyKind: 'gap' | 'before_first' | null;
};

export type PlayerOpts = {
  firstTs: string;
  lastTs: string;
  gaps: Gap[];
  speed: ReplaySpeed;
  onFrame: (frame: PlayerFrame) => void;
  onLiveEdge: () => void;
};

export class RewindPlayer {
  private opts: PlayerOpts;
  private ms: number;
  private playing = false;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private destroyed = false;

  constructor(ms: number, opts: PlayerOpts) {
    this.ms = ms;
    this.opts = opts;
  }

  get timeMs(): number {
    return this.ms;
  }

  get isPlaying(): boolean {
    return this.playing;
  }

  setSpeed(speed: ReplaySpeed): void {
    this.opts = { ...this.opts, speed };
    if (this.playing) {
      this.stopTimer();
      this.schedule();
    }
  }

  setGaps(gaps: Gap[], firstTs: string, lastTs: string): void {
    this.opts = { ...this.opts, gaps, firstTs, lastTs };
  }

  async seek(ms: number): Promise<void> {
    this.ms = ms;
    await this.emit();
    void this.prefetch();
  }

  play(): void {
    if (this.playing) return;
    this.playing = true;
    this.schedule();
  }

  pause(): void {
    this.playing = false;
    this.stopTimer();
  }

  destroy(): void {
    this.destroyed = true;
    this.pause();
  }

  private stopTimer(): void {
    if (this.timer != null) {
      clearTimeout(this.timer);
      this.timer = null;
    }
  }

  private wallMsPerStep(): number {
    // One chunk step = 10 s of recording. Wall time = 10000 / speed.
    return 10_000 / this.opts.speed;
  }

  private schedule(): void {
    this.stopTimer();
    if (!this.playing || this.destroyed) return;
    this.timer = setTimeout(() => {
      void this.tick();
    }, this.wallMsPerStep());
  }

  private async tick(): Promise<void> {
    if (!this.playing || this.destroyed) return;
    let next = nextStepMs(this.ms);
    if (isAtOrPastLiveEdge(next, this.opts.lastTs)) {
      this.playing = false;
      this.opts.onLiveEdge();
      return;
    }
    // Never invent frames inside a gap: jump to gap end.
    const skipped = skipGapForward(next, this.opts.gaps, this.opts.lastTs);
    if (skipped == null) {
      this.playing = false;
      this.opts.onLiveEdge();
      return;
    }
    next = skipped;
    this.ms = next;
    await this.emit();
    void this.prefetch();
    this.schedule();
  }

  private async emit(): Promise<void> {
    const { firstTs, gaps } = this.opts;
    const honesty = honestyForMoment(this.ms, firstTs, gaps);
    if (honesty.kind != null) {
      this.opts.onFrame({
        ms: this.ms,
        vehicles: [],
        honesty: honesty.text,
        honestyKind: honesty.kind,
      });
      return;
    }
    try {
      const { day, hhmm } = chunkKeyFor(this.ms);
      const chunk = await fetchChunkCached(day, hhmm);
      if (this.destroyed) return;
      const decoded = decodeChunkAt(chunk, this.ms);
      this.opts.onFrame({
        ms: this.ms,
        vehicles: decoded.vehicles,
        honesty: null,
        honestyKind: null,
      });
    } catch {
      if (this.destroyed) return;
      // Missing chunk inside the recording window — do not invent vehicles.
      this.opts.onFrame({
        ms: this.ms,
        vehicles: [],
        honesty: honesty.text ?? 'No recording for this time',
        honestyKind: honesty.kind ?? 'gap',
      });
    }
  }

  private async prefetch(): Promise<void> {
    const keys = prefetchKeys(this.ms, this.opts.speed);
    await Promise.all(
      keys.map((k) =>
        fetchChunkCached(k.day, k.hhmm).catch(() => {
          /* missing chunk is fine */
        }),
      ),
    );
  }
}
