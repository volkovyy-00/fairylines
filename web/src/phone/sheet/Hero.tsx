import { blockedMin, humanEdgeLabel } from '../format';
import type { LiveJam } from '../types';

function jamTitle(jam: LiveJam): string {
  return humanEdgeLabel(jam.from_name, jam.to_name);
}

export function Hero(props: {
  jam: LiveJam | null;
  /** live body ts for open jam blocked_min */
  liveTs: string | null;
  tramsNow: number | null;
  openCount: number;
  /** When set, counter is replay (never "trams live"). */
  tramLabel?: string | null;
  /** REPLAY jam hero: stop names + badges + OBSERVED · n trams stuck. */
  observed?: boolean;
  /** LIVE empty hero: "/api/stats".jams count in the last-10-days line. */
  jamsLastDays?: number | null;
}) {
  const { jam, liveTs, tramsNow, openCount, tramLabel, observed, jamsLastDays } =
    props;
  const countLabel = tramLabel ?? 'trams live';

  if (observed && jam) {
    const end = jam.t_clear ?? liveTs ?? jam.t_detect;
    const blocked = blockedMin(jam.t_start, end);
    return (
      <div className="fl-hero">
        <div className="fl-hero-row">
          <div>
            <h2 className="fl-headline">{jamTitle(jam)}</h2>
            <p className="fl-badge-line">
              {jam.lines.map((l) => (
                <span key={l} className="fl-line-chip">
                  {l}
                </span>
              ))}
              <span>
                · {blocked} min blocked · {jam.severity}
              </span>
            </p>
            <p className="fl-muted">
              OBSERVED · {jam.n_queued} trams stuck
            </p>
          </div>
          <div className="fl-hero-num-wrap">
            <div className="fl-hero-num">{jam.n_queued}</div>
            <div className="fl-muted">trams queued</div>
          </div>
        </div>
      </div>
    );
  }

  if (!jam || jam.state === 'CLEARED') {
    const emptyLine =
      jamsLastDays != null && Number.isFinite(jamsLastDays)
        ? `No tram jam right now · ${Math.max(0, Math.round(jamsLastDays))} jams in the last 10 days`
        : 'No tram jam right now';
    return (
      <div className="fl-hero-row">
        <div>
          <p className="fl-status-line">{emptyLine}</p>
        </div>
        {tramsNow != null ? (
          <div className="fl-hero-num-wrap">
            <div className="fl-hero-num">{tramsNow}</div>
            <div className="fl-muted">{countLabel}</div>
          </div>
        ) : null}
      </div>
    );
  }

  const end = jam.t_clear ?? liveTs ?? jam.t_detect;
  const blocked = blockedMin(jam.t_start, end);
  const status =
    openCount === 1 ? '1 tram jam right now' : `${openCount} tram jams right now`;

  return (
    <div className="fl-hero">
      <p className="fl-status-line">{status}</p>
      <div className="fl-hero-row">
        <div>
          <h2 className="fl-headline">{jamTitle(jam)}</h2>
          <p className="fl-badge-line">
            {jam.lines.map((l) => (
              <span key={l} className="fl-line-chip">
                {l}
              </span>
            ))}
            <span>
              · {blocked} min blocked · {jam.severity}
            </span>
          </p>
        </div>
        <div className="fl-hero-num-wrap">
          <div className="fl-hero-num">{jam.n_queued}</div>
          <div className="fl-muted">trams queued</div>
        </div>
      </div>
    </div>
  );
}

export function OtherJamRow(props: {
  jam: LiveJam;
  onSelect: (jamId: string) => void;
}) {
  const { jam, onSelect } = props;
  return (
    <button
      type="button"
      className="fl-jam-row"
      onClick={() => onSelect(jam.jam_id)}
    >
      {humanEdgeLabel(jam.from_name, jam.to_name)}
    </button>
  );
}
