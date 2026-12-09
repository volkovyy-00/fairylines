import type { ReplaySpeed } from './types';

const SPEEDS: ReplaySpeed[] = [1, 10, 60];

export type PlayControlsProps = {
  playing: boolean;
  speed: ReplaySpeed;
  onTogglePlay: () => void;
  onSpeed: (speed: ReplaySpeed) => void;
};

/** Play / pause and 1x · 10x · 60x. Visible label: Playback speed. */
export function PlayControls({ playing, speed, onTogglePlay, onSpeed }: PlayControlsProps) {
  return (
    <div>
      <div className="fl-rewind__label">Playback speed</div>
      <div className="fl-play">
        <button type="button" className="fl-play__btn" onClick={onTogglePlay} aria-pressed={playing}>
          {playing ? 'Pause' : 'Play'}
        </button>
        <div className="fl-play__speeds" role="radiogroup" aria-label="Playback speed">
          {SPEEDS.map((s) => (
            <button
              key={s}
              type="button"
              role="radio"
              aria-checked={speed === s}
              className={`fl-play__speed${speed === s ? ' fl-play__speed--on' : ''}`}
              onClick={() => onSpeed(s)}
            >
              {s}x
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
