import { useEffect, useRef, useState } from 'react';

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
 * Starts scrolled to today; right-edge fade hints more days when overflow.
 */
export function DayPicker({ days, selectedDay, today, onSelectDay }: DayPickerProps) {
  const rowRef = useRef<HTMLDivElement>(null);
  const [canScrollMore, setCanScrollMore] = useState(false);

  useEffect(() => {
    const row = rowRef.current;
    if (!row) return;
    const targetDay = selectedDay && days.some((d) => d.day === selectedDay)
      ? selectedDay
      : today;
    const btn = row.querySelector<HTMLElement>(`[data-day="${targetDay}"]`);
    btn?.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'instant' });
  }, [days, selectedDay, today]);

  useEffect(() => {
    const row = rowRef.current;
    if (!row) return;
    const update = () => {
      setCanScrollMore(row.scrollWidth > row.clientWidth + 4);
    };
    update();
    row.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
    return () => {
      row.removeEventListener('scroll', update);
      window.removeEventListener('resize', update);
    };
  }, [days]);

  return (
    <div
      className={`fl-doors${canScrollMore ? ' fl-doors--scrollable' : ''}`}
      role="listbox"
      aria-label="Recorded days"
    >
      <div className="fl-doors__row" ref={rowRef}>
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
              data-day={d.day}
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
      {canScrollMore ? (
        <div className="fl-doors__hint" aria-hidden>
          swipe
        </div>
      ) : null}
    </div>
  );
}
