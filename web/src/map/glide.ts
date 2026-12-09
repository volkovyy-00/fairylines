/**
 * LIVE tram glide: a per-tram waypoint queue.
 *
 * Each new GPS fix appends one segment whose duration is that tram's own
 * fix_ts delta (clamped). Segments play in order, so a dot always travels
 * fix → fix at the speed the tram really had, and a poll that brings no new
 * fix for a tram changes nothing for it.
 *
 * The dot only ever sits between observed fixes (never extrapolated). When
 * the queue is about to run dry the playback rate tapers so the dot eases
 * instead of stopping dead; when a backlog builds it catches up gently.
 *
 * Pure (no DOM, no clock) so it can be unit-tested and tuned offline.
 */

/** Tunables (one object so tests / offline tuning can vary them). */
export const GLIDE = {
  /** Segment duration = own fix_ts delta, clamped to this range. */
  minMs: 10_000,
  maxMs: 60_000,
  /** Below this much buffered motion the playback rate eases down. */
  taperMs: 30_000,
  /** Slowest eased rate: the dot keeps creeping until the last metre. */
  minRate: 0.1,
  /** Ease curve exponent: rate = (buffered / taperMs) ** taperPow. */
  taperPow: 1,
  /** Above this much buffered motion the dot catches up (rate > 1). */
  catchupMs: 90_000,
  maxRate: 1.25,
  /** Backlog beyond this is dropped (place at the newest fix). */
  maxBacklogMs: 240_000,
  /** A glide is stretched (within the clamp) so the dot goes no faster than this. */
  cruiseMps: 18,
  /** Still faster after stretching: a GPS glitch → place instantly. */
  maxSpeedMps: 30,
};

/** A move routed along the wires: vertices + cumulative metres. */
export type GlidePath = { pts: [number, number][]; cum: number[]; len: number };

export type GlideSeg = {
  lat: number;
  lon: number;
  dur: number;
  /** When set the dot follows this polyline by distance; else the straight chord. */
  path?: GlidePath | null;
};

/** Finds the on-track polyline for a move, or null (→ straight chord). */
export type GlideRoute = (
  aLat: number,
  aLon: number,
  bLat: number,
  bLon: number,
) => GlidePath | null;

export type Glide = {
  /** Drawn position (between observed fixes). */
  lat: number;
  lon: number;
  /** Start of segs[0]. */
  fromLat: number;
  fromLon: number;
  /** Milliseconds already played inside segs[0]. */
  played: number;
  /** Pending segments; segs[0] is the one being played. */
  segs: GlideSeg[];
  /** Newest fix (end of the queue). */
  endLat: number;
  endLon: number;
  /** fix_ts (epoch s) of the newest fix; null when the feed has none. */
  fixTs: number | null;
};

export type PushResult = 'same' | 'glide' | 'jump';

const R = 6_371_000;

function distM(aLat: number, aLon: number, bLat: number, bLon: number): number {
  const rad = Math.PI / 180;
  const x = (bLon - aLon) * rad * Math.cos(((aLat + bLat) / 2) * rad);
  const y = (bLat - aLat) * rad;
  return Math.hypot(x, y) * R;
}

export function clampSlideMs(ms: number): number {
  return Math.min(GLIDE.maxMs, Math.max(GLIDE.minMs, ms));
}

export function glideStart(lat: number, lon: number, fixTs: number | null): Glide {
  return {
    lat,
    lon,
    fromLat: lat,
    fromLon: lon,
    played: 0,
    segs: [],
    endLat: lat,
    endLon: lon,
    fixTs,
  };
}

/** Milliseconds of motion still queued. */
export function glideBuffered(g: Glide): number {
  let ms = -g.played;
  for (const s of g.segs) ms += s.dur;
  return Math.max(0, ms);
}

/** Drop the queue and place the dot at (lat, lon). */
export function glidePlace(
  g: Glide,
  lat: number = g.endLat,
  lon: number = g.endLon,
): void {
  g.segs = [];
  g.played = 0;
  g.lat = g.fromLat = g.endLat = lat;
  g.lon = g.fromLon = g.endLon = lon;
}

/**
 * Offer the tram's fix from the newest poll.
 * - same fix (or an older one from a stale cache) → untouched
 * - farther than jumpM from the previous fix, or impossibly fast → jump
 * - otherwise → queue one segment lasting the tram's own fix_ts delta
 *   (clamped; stretched inside the clamp if that would exceed cruising speed)
 *
 * `hintMs` is used only when the feed carries no usable fix_ts.
 * `durMs` (REPLAY callers) sets the segment duration outright, unclamped.
 */
export function glidePush(
  g: Glide,
  lat: number,
  lon: number,
  fixTs: number | null,
  o: { jumpM: number; hintMs: number; durMs?: number; route?: GlideRoute },
): PushResult {
  if (fixTs != null && g.fixTs != null) {
    if (fixTs <= g.fixTs) return 'same';
  } else if (fixTs == null && lat === g.endLat && lon === g.endLon) {
    return 'same';
  }

  const moved = distM(g.endLat, g.endLon, lat, lon);
  const fixed = o.durMs != null && o.durMs > 0;
  let dur = fixed
    ? o.durMs!
    : fixTs != null && g.fixTs != null
      ? clampSlideMs((fixTs - g.fixTs) * 1000)
      : clampSlideMs(o.hintMs);
  g.fixTs = fixTs;

  if (moved > o.jumpM) {
    glidePlace(g, lat, lon);
    return 'jump';
  }
  // Follow the wires when a plausible route exists; else the straight chord.
  let path = moved > 1 && o.route ? o.route(g.endLat, g.endLon, lat, lon) : null;
  if (path && path.pts.length < 2) path = null;
  // A short fix_ts delta after a long silence would make the dot sprint:
  // stretch the glide (still inside the clamp) down to a tram's cruising speed.
  const fit = (len: number): number =>
    fixed ? dur : Math.min(GLIDE.maxMs, Math.max(dur, (len / GLIDE.cruiseMps) * 1000));
  if (path && path.len / (fit(path.len) / 1000) > GLIDE.maxSpeedMps) path = null;
  dur = fit(path ? path.len : moved);
  if (moved / (dur / 1000) > GLIDE.maxSpeedMps) {
    glidePlace(g, lat, lon);
    return 'jump';
  }
  // Tab was throttled / feed burst: never replay minutes of stale motion.
  if (glideBuffered(g) > GLIDE.maxBacklogMs) glidePlace(g);

  if (g.segs.length === 0) {
    g.fromLat = g.lat;
    g.fromLon = g.lon;
    g.played = 0;
  }
  g.segs.push(path ? { lat, lon, dur, path } : { lat, lon, dur });
  g.endLat = lat;
  g.endLon = lon;
  return 'glide';
}

/** Point at fraction u (0..1) of a path's length. */
export function pointAlong(path: GlidePath, u: number): [number, number] {
  const { pts, cum } = path;
  const s = Math.min(1, Math.max(0, u)) * path.len;
  let lo = 0;
  let hi = cum.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (cum[mid]! <= s) lo = mid;
    else hi = mid;
  }
  const a = pts[lo]!;
  const b = pts[hi]!;
  const span = cum[hi]! - cum[lo]!;
  const t = span > 0 ? (s - cum[lo]!) / span : 0;
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
}

/** Playback rate for the current amount of buffered motion. */
export function glideRate(bufferedMs: number): number {
  if (bufferedMs < GLIDE.taperMs) {
    return Math.max(GLIDE.minRate, (bufferedMs / GLIDE.taperMs) ** GLIDE.taperPow);
  }
  if (bufferedMs > GLIDE.catchupMs) {
    return Math.min(
      GLIDE.maxRate,
      1 + (bufferedMs - GLIDE.catchupMs) / GLIDE.catchupMs,
    );
  }
  return 1;
}

/**
 * Advance the drawn position by dtMs of wall time.
 * Returns true while motion is still queued (keep the frame loop alive).
 */
export function glideAdvance(g: Glide, dtMs: number): boolean {
  if (g.segs.length === 0) return false;
  let left = dtMs * glideRate(glideBuffered(g));
  while (g.segs.length > 0) {
    const seg = g.segs[0]!;
    const room = seg.dur - g.played;
    if (left < room) {
      g.played += left;
      const u = g.played / seg.dur;
      if (seg.path) {
        const p = pointAlong(seg.path, u);
        g.lat = p[0];
        g.lon = p[1];
      } else {
        g.lat = g.fromLat + (seg.lat - g.fromLat) * u;
        g.lon = g.fromLon + (seg.lon - g.fromLon) * u;
      }
      return true;
    }
    left -= room;
    g.lat = g.fromLat = seg.lat;
    g.lon = g.fromLon = seg.lon;
    g.played = 0;
    g.segs.shift();
  }
  return false;
}
