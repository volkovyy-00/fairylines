import { useCallback, useRef, type PointerEvent as ReactPointerEvent } from 'react';

import type { AnomalyJam, Gap } from './types';
import { parseIsoMs } from './time';

export type TrackBarProps = {
  label: string;
  rangeStartMs: number;
  rangeEndMs: number;
  valueMs: number;
  gaps: Gap[];
  jams: AnomalyJam[];
  /** Snap helper: given a raw ms from the pointer, return the snapped ms. */
  snap: (ms: number) => number;
  onSeek: (ms: number) => void;
  onJamTap: (jam: AnomalyJam) => void;
  /** Pointer-up commit (URL snap); onSeek already live-scrubs the map ~5/s. */
  onDragEnd?: (ms: number) => void;
};

function pct(ms: number, start: number, end: number): number {
  if (end <= start) return 0;
  return Math.max(0, Math.min(100, ((ms - start) / (end - start)) * 100));
}

export function TrackBar({
  label,
  rangeStartMs,
  rangeEndMs,
  valueMs,
  gaps,
  jams,
  snap,
  onSeek,
  onJamTap,
  onDragEnd,
}: TrackBarProps) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const dragging = useRef(false);

  const msFromClientX = useCallback(
    (clientX: number): number => {
      const el = wrapRef.current;
      if (!el) return valueMs;
      const rect = el.getBoundingClientRect();
      const x = Math.max(0, Math.min(rect.width, clientX - rect.left));
      const raw = rangeStartMs + (x / rect.width) * (rangeEndMs - rangeStartMs);
      return snap(raw);
    },
    [rangeStartMs, rangeEndMs, snap, valueMs],
  );

  const onPointerDown = (e: ReactPointerEvent<HTMLDivElement>) => {
    if ((e.target as HTMLElement).closest('.fl-track__jam')) return;
    dragging.current = true;
    e.currentTarget.setPointerCapture(e.pointerId);
    onSeek(msFromClientX(e.clientX));
  };

  const onPointerMove = (e: ReactPointerEvent<HTMLDivElement>) => {
    if (!dragging.current) return;
    onSeek(msFromClientX(e.clientX));
  };

  const onPointerUp = (e: ReactPointerEvent<HTMLDivElement>) => {
    if (!dragging.current) return;
    dragging.current = false;
    const ms = msFromClientX(e.clientX);
    onSeek(ms);
    onDragEnd?.(ms);
  };

  const thumbLeft = pct(valueMs, rangeStartMs, rangeEndMs);

  return (
    <div className="fl-track">
      <div className="fl-rewind__label">{label}</div>
      <div
        className="fl-track__bar-wrap"
        ref={wrapRef}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={onPointerUp}
      >
        <div className="fl-track__bar" aria-hidden>
          <div className="fl-track__recorded" />
          {gaps.map((g) => {
            const from = parseIsoMs(g.from);
            const to = parseIsoMs(g.to);
            if (!Number.isFinite(from) || !Number.isFinite(to)) return null;
            if (to <= rangeStartMs || from >= rangeEndMs) return null;
            const left = pct(Math.max(from, rangeStartMs), rangeStartMs, rangeEndMs);
            const right = pct(Math.min(to, rangeEndMs), rangeStartMs, rangeEndMs);
            return (
              <div
                key={`${g.from}-${g.to}`}
                className="fl-track__gap"
                style={{ left: `${left}%`, width: `${Math.max(0.5, right - left)}%` }}
              />
            );
          })}
          {jams.map((j) => {
            const start = parseIsoMs(j.t_start);
            const end = j.t_clear != null ? parseIsoMs(j.t_clear) : rangeEndMs;
            if (!Number.isFinite(start)) return null;
            if (end <= rangeStartMs || start >= rangeEndMs) return null;
            const left = pct(Math.max(start, rangeStartMs), rangeStartMs, rangeEndMs);
            const right = pct(Math.min(end, rangeEndMs), rangeStartMs, rangeEndMs);
            const width = Math.max(
              /* mark-min as % of bar — keep ≥ 6px via minWidth in CSS */
              right - left,
              0.4,
            );
            return (
              <button
                key={j.jam_id}
                type="button"
                className="fl-track__jam"
                title={`${j.from_name} → ${j.to_name}`}
                aria-label={`Jam at ${j.from_name} → ${j.to_name}`}
                style={{ left: `${left}%`, width: `${width}%` }}
                onClick={(e) => {
                  e.stopPropagation();
                  onJamTap(j);
                }}
              />
            );
          })}
        </div>
        <div
          className="fl-track__thumb"
          role="slider"
          aria-label={label}
          aria-valuemin={rangeStartMs}
          aria-valuemax={rangeEndMs}
          aria-valuenow={valueMs}
          style={{ left: `${thumbLeft}%` }}
        />
      </div>
    </div>
  );
}
