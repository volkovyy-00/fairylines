import { fmtCompactCount, fmtCount, fmtDMon } from '../format';
import type { Stats } from '../types';

/** Sketch 8 counters — DESIGN.md labels on snapshot/position totals. */
export function CountersRow({ stats }: { stats: Stats }) {
  if (stats.first_ts == null) return null;
  const first = fmtDMon(stats.first_ts);
  const leadN = stats.lead.n_with_alert;
  const median = stats.lead.median_min;
  return (
    <section className="fl-counters" aria-label="Recording counters">
      <p>
        {fmtCount(stats.snapshots)} snapshots · {fmtCompactCount(stats.positions)}{' '}
        positions · {stats.days} days since {first}
      </p>
      <p>{fmtCount(stats.jams)} jams detected</p>
      {leadN >= 1 && median != null ? (
        <p>
          median lead {median} min · {leadN} of {fmtCount(stats.jams)} with an alert
          naming the stop
        </p>
      ) : null}
    </section>
  );
}
