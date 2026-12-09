import type { AppMode } from '../../data/clock';
import { fmtDMon, fmtHm, fmtReplayMark } from '../format';

/** Shown beside the LIVE badge: tram dots trail their newest fix by the glide buffer. */
export const LIVE_DELAY_NOTE = '~1 min delay';

/** Pure status-line text — tested without a DOM. */
export function statusBadgeText(props: {
  mode: AppMode;
  ageS: number | null;
  replayTs?: string | null;
  speed?: 1 | 10 | 60;
}): string {
  const { mode, ageS, replayTs, speed = 1 } = props;
  if (mode === 'LIVE') {
    const n = ageS ?? 0;
    return n >= 40 ? `last update ${n} s ago` : `LIVE · ${n} s ago`;
  }
  if (mode === 'WHAT-IF') return 'WHAT-IF · simulation';
  const fromMark = replayTs ? fmtReplayMark(replayTs) : null;
  if (fromMark) return `REPLAY · ${fromMark.day} ${fromMark.hm} · ${speed}×`;
  if (replayTs) return `REPLAY · ${fmtDMon(replayTs)} ${fmtHm(replayTs)} · ${speed}×`;
  return `REPLAY · ${speed}×`;
}

export function StatusBadge(props: {
  mode: AppMode;
  /** Seconds since last good live poll */
  ageS: number | null;
  /**
   * Replayed moment: ISO string or compact URL `t` (YYYYMMDDTHHMM[SS]).
   * Never pass live wall-clock / feed `ts` here.
   */
  replayTs?: string | null;
  speed?: 1 | 10 | 60;
  /** @deprecated MODELLED chip lives once on Snowdrift / Closure — ignored. */
  modelled?: boolean;
  /** WHAT-IF banner exit — clears block via back-to-live. */
  onExitWhatIf?: () => void;
}) {
  const { mode, ageS, replayTs, speed = 1, onExitWhatIf } = props;
  const text = statusBadgeText({ mode, ageS, replayTs, speed });
  const className =
    mode === 'LIVE' ? 'fl-live' : mode === 'WHAT-IF' ? 'fl-whatif' : 'fl-replay';
  return (
    <div className="fl-status-badge" role="status">
      <span className={className}>
        {mode === 'LIVE' ? <span className="fl-live-dot" aria-hidden /> : null}
        {text}
      </span>
      {/* Dots glide through buffered fixes, so they trail the feed by 45–70 s. */}
      {mode === 'LIVE' ? (
        <span
          className="fl-live-delay"
          title="Tram dots are drawn about a minute behind their newest GPS fix so they can move smoothly."
        >
          {LIVE_DELAY_NOTE}
        </span>
      ) : null}
      {mode === 'WHAT-IF' && onExitWhatIf ? (
        <button
          type="button"
          className="fl-exit-whatif"
          onClick={onExitWhatIf}
        >
          Exit what-if
        </button>
      ) : null}
    </div>
  );
}
