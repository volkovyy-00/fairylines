import { fmtDMon, fmtHm } from '../format';

export function StatusBadge(props: {
  mode: 'LIVE' | 'REPLAY';
  /** Seconds since last good live poll */
  ageS: number | null;
  /** Replay moment ISO or compact */
  replayTs?: string | null;
  speed?: 1 | 10 | 60;
  modelled?: boolean;
}) {
  const { mode, ageS, replayTs, speed = 1, modelled } = props;
  let text: string;
  if (mode === 'LIVE') {
    const n = ageS ?? 0;
    text = n >= 40 ? `last update ${n} s ago` : `LIVE · ${n} s ago`;
  } else {
    const day = replayTs ? fmtDMon(replayTs) : '';
    const hm = replayTs ? fmtHm(replayTs) : '';
    text = `REPLAY · ${day} ${hm} · ${speed}×`;
  }
  return (
    <div className="fl-status-badge" role="status">
      <span className={mode === 'LIVE' ? 'fl-live' : 'fl-replay'}>
        {mode === 'LIVE' ? <span className="fl-live-dot" aria-hidden /> : null}
        {text}
      </span>
      {modelled ? <span className="fl-chip-modelled">MODELLED</span> : null}
    </div>
  );
}
