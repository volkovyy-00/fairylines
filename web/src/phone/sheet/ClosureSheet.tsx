import { useMemo } from 'react';
import { fmtQueueM } from '../format';
import type { ClosureResponse } from '../types';
import { ModelledChip } from './ModelledChip';

const BLOCK_OPTS = [10, 20, 30, 60] as const;

/** Primary exit copy while the block is still active (owner UX P1#4). */
export function closureExitLabel(ended: boolean): string {
  return ended ? 'Back to live map' : 'Exit what-if';
}

export function ClosureSheet(props: {
  label: string;
  closure: ClosureResponse;
  blockMin: 10 | 20 | 30 | 60;
  sliderMin: number;
  onBlockMin: (m: 10 | 20 | 30 | 60) => void;
  onSlider: (m: number) => void;
  onClear: () => void;
}) {
  const { label, closure, blockMin, sliderMin, onBlockMin, onSlider, onClear } = props;
  const frame = useMemo(
    () => closure.frames.find((f) => f.m === sliderMin) ?? closure.frames[0]!,
    [closure.frames, sliderMin],
  );
  const ended = sliderMin > blockMin;
  const goneBy = ended
    ? closure.frames.find((f) => f.m > blockMin && f.held === 0)?.m ?? blockMin
    : null;

  return (
    <section className="fl-closure" aria-label="Block the track here">
      <h2 className="fl-row-title">
        {ended ? `${label}: back on` : 'Block the track here'}
      </h2>
      <div className="fl-hero-row">
        <div>
          <div className="fl-headline">{label}</div>
          {ended && goneBy != null ? (
            <p className="fl-muted">Queue gone by +{goneBy} min</p>
          ) : (
            <p className="fl-muted">trams held at +{sliderMin} min</p>
          )}
        </div>
        <div className="fl-hero-num" aria-label="trams held">
          {frame.held}
        </div>
      </div>
      <p className="fl-badge-line">
        {frame.lines.map((l) => (
          <span key={l} className="fl-line-chip">
            {l}
          </span>
        ))}
        <span>
          · {fmtQueueM(frame.queue_m)} of queue
        </span>
        <ModelledChip />
      </p>

      <label className="fl-control-label" htmlFor="fl-block-min">
        How long the track stays blocked
      </label>
      <div id="fl-block-min" className="fl-seg" role="group">
        {BLOCK_OPTS.map((m) => (
          <button
            key={m}
            type="button"
            className={m === blockMin ? 'fl-seg-on' : undefined}
            aria-pressed={m === blockMin}
            onClick={() => onBlockMin(m)}
          >
            {m}
          </button>
        ))}
        <span className="fl-muted">min</span>
      </div>

      <label className="fl-control-label" htmlFor="fl-block-slider">
        Time since the block began
        <span className="fl-muted"> +{sliderMin} min</span>
      </label>
      <input
        id="fl-block-slider"
        className="fl-slider"
        type="range"
        min={0}
        max={60}
        step={1}
        value={sliderMin}
        aria-valuemin={0}
        aria-valuemax={60}
        aria-valuenow={sliderMin}
        onChange={(e) => onSlider(Number(e.target.value))}
      />
      <div className="fl-slider-ends">
        <span>start</span>
        <span>+60 min</span>
      </div>

      <button type="button" className="fl-primary" onClick={onClear}>
        {closureExitLabel(ended)}
      </button>
    </section>
  );
}
