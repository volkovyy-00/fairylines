import { fmtDMon, parseTs } from '../format';
import type { AreaJamDot } from '../types';

export type { AreaJamDot };

/** Hidden when the jam is the only recorded jam with that area_name. */
export function JamsHereSince(props: {
  areaName: string;
  firstTs: string | null;
  marks: AreaJamDot[];
  selectedJamId: string | null;
  onSelect: (jamId: string, tDetect: string) => void;
}) {
  const { areaName, firstTs, marks, selectedJamId, onSelect } = props;
  if (firstTs == null) return null;
  const ofArea = marks.filter((m) => m.area_name === areaName);
  if (ofArea.length <= 1) return null;

  const firstDay = fmtDMon(firstTs);
  const times = ofArea.map((m) => parseTs(m.t_detect).getTime());
  const tMin = Math.min(...times);
  const tMax = Math.max(...times);
  const span = Math.max(1, tMax - tMin);

  const first = ofArea[0]!;
  const last = ofArea[ofArea.length - 1]!;
  const selected = ofArea.find((m) => m.jam_id === selectedJamId) ?? null;
  const labelMarks: AreaJamDot[] = [first];
  if (
    selected &&
    selected.jam_id !== first.jam_id &&
    selected.jam_id !== last.jam_id
  ) {
    labelMarks.push(selected);
  }
  if (last.jam_id !== first.jam_id) labelMarks.push(last);

  return (
    <section className="fl-jams-here" aria-label={`Jams here since ${firstDay}`}>
      <h3 className="fl-row-title">Jams here since {firstDay}</h3>
      <div className="fl-jams-bar" role="list">
        {ofArea.map((m) => {
          const left = ((parseTs(m.t_detect).getTime() - tMin) / span) * 100;
          const selectedDot = m.jam_id === selectedJamId;
          return (
            <button
              key={m.jam_id}
              type="button"
              role="listitem"
              className={selectedDot ? 'fl-jam-dot fl-jam-dot-sel' : 'fl-jam-dot'}
              style={{ left: `${left}%` }}
              aria-label={`Jam at ${fmtDMon(m.t_detect)}`}
              onClick={() => onSelect(m.jam_id, m.t_detect)}
            />
          );
        })}
      </div>
      <div className="fl-jams-labels">
        {labelMarks.map((m) => (
          <span key={m.jam_id}>{fmtDMon(m.t_detect)}</span>
        ))}
      </div>
      <p className="fl-jams-sub">
        jammed {ofArea.length}× since {firstDay}
      </p>
    </section>
  );
}
