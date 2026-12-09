import { fmtQueueM } from '../format';
import type { Forecast } from '../types';
import { ModelledChip } from './ModelledChip';

export function SnowdriftRow(props: {
  forecast: Forecast | null;
  /** Featured replay shows honesty asof line */
  asofLabel?: string | null;
}) {
  const { forecast, asofLabel } = props;
  if (!forecast) return null;

  const frames =
    forecast.frames.filter(
      (f) => f.plus_min === 10 || f.plus_min === 20 || f.plus_min === 30,
    ) ?? [];
  if (frames.length === 0 && !asofLabel) return null;

  return (
    <section className="fl-snowdrift" aria-label="Snowdrift">
      <div className="fl-snowdrift-head">
        <h3 className="fl-row-title">Snowdrift (blast radius)</h3>
        <ModelledChip />
      </div>
      {asofLabel ? <p className="fl-asof">{asofLabel}</p> : null}
      {frames.length > 0 ? (
        <div className="fl-snowdrift-cols">
          {frames.map((f) => (
            <div key={f.plus_min} className="fl-snowdrift-col">
              <div className="fl-label">+{f.plus_min}</div>
              <div className="fl-num">{f.held}</div>
              <div className="fl-muted">trams</div>
              <div className="fl-num">{fmtQueueM(f.queue_m)}</div>
            </div>
          ))}
        </div>
      ) : null}
    </section>
  );
}
