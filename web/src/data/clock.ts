/**
 * Sole reader/writer of page-URL keys: t, jam, x, block, min
 * (contracts/conventions.md "Page URL keys").
 *
 * App mode is derived only from this clock (single source of truth):
 * WHAT-IF if `block` is set, else REPLAY if `t` is set, else LIVE.
 */

export type ReplaySpeed = 1 | 10 | 60;
export type BlockMinutes = 10 | 20 | 30 | 60;

/** UI mode derived from ClockState — never invent a parallel flag. */
export type AppMode = 'LIVE' | 'REPLAY' | 'WHAT-IF';

export type ClockState = {
  /** Replay mark: YYYYMMDDTHHMM or snapped YYYYMMDDTHHMMSS; null = LIVE. */
  t: string | null;
  /** Raw jam_id (decoded); null when absent. */
  jam: string | null;
  /** Playback speed; null when absent. */
  x: ReplaySpeed | null;
  /** Closure target: edge key or area:… key (decoded); null when absent. */
  block: string | null;
  /** Closure minutes; null when absent. */
  min: BlockMinutes | null;
};

export type ClockPatch = Partial<ClockState>;

const SPEEDS = new Set<number>([1, 10, 60]);
const MINS = new Set<number>([10, 20, 30, 60]);
const T_MARK = /^(\d{8}T\d{4})(\d{2})?$/;

type Listener = (state: ClockState) => void;
const listeners = new Set<Listener>();
let listening = false;

/** Encode jam_id / block: `>` → %3E, `@` → %40; leave `:` unencoded. */
export function encodeId(value: string): string {
  return value.replaceAll(">", "%3E").replaceAll("@", "%40");
}

export function decodeId(value: string): string {
  return value.replaceAll("%3E", ">").replaceAll("%3e", ">").replaceAll("%40", "@");
}

/** Snap YYYYMMDDTHHMMSS down to a 10 s step; leave YYYYMMDDTHHMM alone. */
export function snapT(raw: string): string | null {
  const m = T_MARK.exec(raw);
  if (!m) return null;
  const base = m[1];
  const sec = m[2];
  if (sec === undefined) return base;
  const snapped = String(Math.floor(Number(sec) / 10) * 10).padStart(2, "0");
  return `${base}${snapped}`;
}

function parseSpeed(raw: string | null): ReplaySpeed | null {
  if (raw === null || raw === "") return null;
  const n = Number(raw);
  return SPEEDS.has(n) ? (n as ReplaySpeed) : null;
}

function parseMin(raw: string | null): BlockMinutes | null {
  if (raw === null || raw === "") return null;
  const n = Number(raw);
  return MINS.has(n) ? (n as BlockMinutes) : null;
}

function readSearch(search: string): ClockState {
  const q = new URLSearchParams(search.startsWith("?") ? search.slice(1) : search);
  const tRaw = q.get("t");
  const jamRaw = q.get("jam");
  const blockRaw = q.get("block");
  return {
    t: tRaw ? snapT(tRaw) : null,
    jam: jamRaw ? decodeId(jamRaw) : null,
    x: parseSpeed(q.get("x")),
    block: blockRaw ? decodeId(blockRaw) : null,
    min: parseMin(q.get("min")),
  };
}

export function readClock(search: string = window.location.search): ClockState {
  return readSearch(search);
}

/** Single source of truth for LIVE | REPLAY | WHAT-IF from URL clock keys. */
export function appMode(state: ClockState): AppMode {
  if (state.block != null) return 'WHAT-IF';
  if (state.t != null) return 'REPLAY';
  return 'LIVE';
}

/** Empty clock: no t / jam / x / block / min. */
export function liveClockState(): ClockState {
  return { t: null, jam: null, x: null, block: null, min: null };
}

function buildSearch(state: ClockState): string {
  const parts: string[] = [];
  // block links never set t (conventions.md); if both present, prefer what state holds.
  if (state.t) parts.push(`t=${state.t}`);
  if (state.jam) parts.push(`jam=${encodeId(state.jam)}`);
  if (state.x !== null && state.x !== undefined) parts.push(`x=${state.x}`);
  if (state.block) parts.push(`block=${encodeId(state.block)}`);
  if (state.min !== null && state.min !== undefined) parts.push(`min=${state.min}`);
  return parts.length ? `?${parts.join("&")}` : "";
}

export type WriteClockOpts = {
  /** Default true: history.replaceState. Set false to pushState. */
  replace?: boolean;
};

export function writeClock(patch: ClockPatch, opts: WriteClockOpts = {}): ClockState {
  const current = readClock();
  const next: ClockState = {
    t: patch.t !== undefined ? (patch.t ? snapT(patch.t) : null) : current.t,
    jam: patch.jam !== undefined ? patch.jam : current.jam,
    x: patch.x !== undefined ? patch.x : current.x,
    block: patch.block !== undefined ? patch.block : current.block,
    min: patch.min !== undefined ? patch.min : current.min,
  };
  // A block link always reopens at now; block never sets t (conventions.md).
  if (patch.block !== undefined && patch.block !== null && patch.t === undefined) {
    next.t = null;
  }
  const url = `${window.location.pathname}${buildSearch(next)}${window.location.hash}`;
  const replace = opts.replace !== false;
  if (replace) {
    window.history.replaceState(window.history.state, "", url);
  } else {
    window.history.pushState(window.history.state, "", url);
  }
  notify(next);
  return next;
}

/**
 * "Back to live": drop every page-URL key (t, jam, x, block, min).
 * Callers still clear sheet/map overlays (MODELLED, forecast, jam ring, card).
 */
export function clearToLive(opts: WriteClockOpts = {}): ClockState {
  return writeClock(liveClockState(), opts);
}

function notify(state: ClockState): void {
  for (const cb of listeners) cb(state);
}

function onPopState(): void {
  notify(readClock());
}

export function subscribeClock(listener: Listener): () => void {
  listeners.add(listener);
  if (!listening) {
    window.addEventListener("popstate", onPopState);
    listening = true;
  }
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0 && listening) {
      window.removeEventListener("popstate", onPopState);
      listening = false;
    }
  };
}

/** Test helper: build a query string without touching the window. */
export function formatClockSearch(state: ClockState): string {
  return buildSearch(state);
}
