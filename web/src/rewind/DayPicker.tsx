import type { HistoryDay } from './types';
import { dayOfMonth } from './time';

export type DayPickerProps = {
  days: HistoryDay[];
  /** Prague YYYY-MM-DD of the selected day, or null. */
  selectedDay: string | null;
  /** Today's Prague date (emerald bulb). */
  today: string;
  onSelectDay: (day: HistoryDay) => void;
};

/**
 * Ten advent door bulbs. Tap opens that day in the rewinder (CORE).
 * Lit = door set; partial = first day; emerald = today. Jump-to-door jam is S2 / L9.
 */
export function DayPicker({ days, selectedDay, today, onSelectDay }: DayPickerProps) {
  return (
    <div className="fl-doors" role="listbox" aria-label="Recorded days">
      <div className="fl-doors__row">
        <div className="fl-doors__cable" aria-hidden />
        {days.map((d) => {
          const selected = d.day === selectedDay;
          const isToday = d.day === today;
          const lit = d.door != null;
          const cls = [
            'fl-door',
            d.partial ? 'fl-door--partial' : lit ? 'fl-door--lit' : '',
            isToday ? 'fl-door--today' : '',
            selected ? 'fl-door--selected' : '',
          ]
            .filter(Boolean)
            .join(' ');
          return (
            <button
              key={d.day}
              type="button"
              role="option"
              aria-selected={selected}
              className={cls}
              onClick={() => onSelectDay(d)}
            >
              <span className="fl-door__bulb" aria-hidden />
              <span className="fl-door__num">{dayOfMonth(d.day)}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
