import type { RecentJamRow } from '../recentJams';

/** LIVE empty sheet: last few past jams; tap opens that jam's replay. */
export function RecentJams(props: {
  rows: RecentJamRow[];
  seeAllLabel: string;
  onOpenJam: (jamId: string, tDetect: string) => void;
  onSeeAll: () => void;
}) {
  const { rows, seeAllLabel, onOpenJam, onSeeAll } = props;

  return (
    <section className="fl-recent-jams" aria-label="Recent jams">
      {rows.length > 0 ? (
        <>
          <h3 className="fl-row-title">Recent jams</h3>
          <ul className="fl-recent-list">
            {rows.map((row) => (
              <li key={row.jam_id}>
                <button
                  type="button"
                  className="fl-recent-row"
                  onClick={() => onOpenJam(row.jam_id, row.t_detect)}
                >
                  <span className="fl-recent-title">{row.title}</span>
                  <span className="fl-recent-meta">
                    {row.whenLabel} · {row.stuckLabel}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </>
      ) : null}
      <button type="button" className="fl-jam-row" onClick={onSeeAll}>
        {seeAllLabel}
      </button>
    </section>
  );
}
