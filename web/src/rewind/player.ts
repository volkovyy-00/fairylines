/**
 * Replay player: continuous replay_time clock + look-ahead lerp.
 *
 * replay_time = start + (performance.now() − t0) × speed, advanced every rAF.
 * Never stepped per snapshot. Positions are sampled between prev/next fixes;
 * map receives already-interpolated coords (slideMs 0 → one setData/frame).
 */

import { chunkKeyFor, decodeChunkAllSteps, prefetchKeys } from './chunk';
import { fetchChunkCached } from './fetch';
import { honestyForMoment, isAtOrPastLiveEdge, skipGapForward } from './gaps';
import { ingestStepFixes, sampleAllAt, type MotionFix } from './motion';
import { parseIsoMs } from './time';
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
  private destroyed = false;
  private raf = 0;
  /** Wall-clock anchor for continuous replay_time. */
  private anchorWall = 0;
  /** Replay ms at anchorWall. */
  private anchorReplay = 0;
  /** Per vehicle_id sorted recorded fixes. */
  private fixes = new Map<string, MotionFix[]>();
  private ingested = new Set<string>();
  /** In-flight ensure for the current/next chunks. */
  private loadGen = 0;

  constructor(ms: number, opts: PlayerOpts) {
    this.ms = ms;
    this.opts = opts;
    this.anchorReplay = ms;
  }

  get timeMs(): number {
    return this.ms;
  }

  get isPlaying(): boolean {
    return this.playing;
  }

  setSpeed(speed: ReplaySpeed): void {
    if (this.playing) {
      // Re-anchor so the speed change applies immediately without a time jump.
      const wall = performance.now();
      this.ms = this.anchorReplay + (wall - this.anchorWall) * this.opts.speed;
      this.anchorReplay = this.ms;
      this.anchorWall = wall;
    }
    this.opts = { ...this.opts, speed };
    void this.prefetch(this.ms);
  }

  setGaps(gaps: Gap[], firstTs: string, lastTs: string): void {
    this.opts = { ...this.opts, gaps, firstTs, lastTs };
  }

  async seek(ms: number): Promise<void> {
    this.ms = ms;
    this.anchorReplay = ms;
    this.anchorWall = performance.now();
    await this.ensureLoaded(ms);
    if (this.destroyed) return;
    this.emitSync(ms);
    void this.prefetch(ms);
  }

  play(): void {
    if (this.playing || this.destroyed) return;
    this.playing = true;
    this.anchorWall = performance.now();
    this.anchorReplay = this.ms;
    this.stopRaf();
    this.raf = requestAnimationFrame((t) => this.frame(t));
  }

  pause(): void {
    if (this.playing) {
      const wall = performance.now();
      this.ms = this.anchorReplay + (wall - this.anchorWall) * this.opts.speed;
    }
    this.playing = false;
    this.stopRaf();
  }

  destroy(): void {
    this.destroyed = true;
    this.pause();
    this.fixes.clear();
    this.ingested.clear();
  }

  private stopRaf(): void {
    if (this.raf) {
      cancelAnimationFrame(this.raf);
      this.raf = 0;
    }
  }

  private frame(wallNow: number): void {
    if (!this.playing || this.destroyed) return;

    let next =
      this.anchorReplay + (wallNow - this.anchorWall) * this.opts.speed;

    if (isAtOrPastLiveEdge(next, this.opts.lastTs)) {
      this.playing = false;
      const last = parseIsoMs(this.opts.lastTs);
      this.ms = Number.isFinite(last) ? last : next;
      this.opts.onLiveEdge();
      return;
    }

    // Never invent frames inside a gap: jump to gap end and re-anchor.
    const skipped = skipGapForward(next, this.opts.gaps, this.opts.lastTs);
    if (skipped == null) {
      this.playing = false;
      this.opts.onLiveEdge();
      return;
    }
    if (skipped !== next) {
      next = skipped;
      this.anchorReplay = next;
      this.anchorWall = wallNow;
    }

    this.ms = next;
    // Kick loads without blocking the frame — sample from whatever is ready.
    void this.ensureLoaded(next);
    void this.prefetch(next);
    this.emitSync(next);

    this.raf = requestAnimationFrame((t) => this.frame(t));
  }

  private emitSync(ms: number): void {
    const { firstTs, gaps } = this.opts;
    const honesty = honestyForMoment(ms, firstTs, gaps);
    if (honesty.kind != null) {
      this.opts.onFrame({
        ms,
        vehicles: [],
        honesty: honesty.text,
        honestyKind: honesty.kind,
      });
      return;
    }

    const vehicles = sampleAllAt(this.fixes, ms);
    // If nothing ingested yet for this window, keep an empty frame (seek will fill).
    this.opts.onFrame({
      ms,
      vehicles,
      honesty: null,
      honestyKind: null,
    });
  }

  private async ensureLoaded(ms: number): Promise<void> {
    const gen = ++this.loadGen;
    const keys = prefetchKeys(ms, this.opts.speed);
    // Always include the exact chunk for ms first.
    const cur = chunkKeyFor(ms);
    const ordered = [cur, ...keys.filter((k) => k.day !== cur.day || k.hhmm !== cur.hhmm)];

    await Promise.all(
      ordered.map(async (k) => {
        const id = `${k.day}/${k.hhmm}`;
        if (this.ingested.has(id)) return;
        try {
          const chunk = await fetchChunkCached(k.day, k.hhmm);
          if (this.destroyed || gen !== this.loadGen) return;
          if (this.ingested.has(id)) return;
          const steps = decodeChunkAllSteps(chunk);
          for (const step of steps) {
            ingestStepFixes(this.fixes, step.tsMs, step.vehicles);
          }
          this.ingested.add(id);
        } catch {
          /* missing chunk is fine — honesty / empty sample handles it */
        }
      }),
    );
  }

  private async prefetch(ms: number): Promise<void> {
    const keys = prefetchKeys(ms, this.opts.speed);
    await Promise.all(
      keys.map((k) =>
        fetchChunkCached(k.day, k.hhmm)
          .then((chunk) => {
            const id = `${k.day}/${k.hhmm}`;
            if (this.destroyed || this.ingested.has(id)) return;
            const steps = decodeChunkAllSteps(chunk);
            for (const step of steps) {
              ingestStepFixes(this.fixes, step.tsMs, step.vehicles);
            }
            this.ingested.add(id);
          })
          .catch(() => {
            /* missing chunk is fine */
          }),
      ),
    );
  }
}
