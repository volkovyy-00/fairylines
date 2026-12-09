import { useCallback, useRef, type PointerEvent, type ReactNode } from 'react';
import type { SheetHeight } from '../types';

const ORDER: SheetHeight[] = ['peek', 'half', 'full'];

export function Sheet(props: {
  height: SheetHeight;
  /** half becomes 60dvh when block or replay */
  tallHalf?: boolean;
  onHeight: (h: SheetHeight) => void;
  pinned?: ReactNode;
  children: ReactNode;
}) {
  const { height, tallHalf, onHeight, pinned, children } = props;
  const startY = useRef<number | null>(null);

  const cycle = useCallback(() => {
    const i = ORDER.indexOf(height);
    onHeight(ORDER[(i + 1) % ORDER.length]!);
  }, [height, onHeight]);

  const onPointerDown = (e: PointerEvent<HTMLDivElement>) => {
    startY.current = e.clientY;
  };
  const onPointerUp = (e: PointerEvent<HTMLDivElement>) => {
    if (startY.current == null) return;
    const dy = e.clientY - startY.current;
    startY.current = null;
    if (Math.abs(dy) < 24) {
      cycle();
      return;
    }
    const i = ORDER.indexOf(height);
    if (dy < 0) onHeight(ORDER[Math.min(ORDER.length - 1, i + 1)]!);
    else onHeight(ORDER[Math.max(0, i - 1)]!);
  };

  const cls = [
    'fl-sheet',
    `fl-sheet-${height}`,
    tallHalf ? 'fl-sheet-tall-half' : '',
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <div className={cls} role="region" aria-label="Sheet">
      <div
        className="fl-sheet-handle"
        onPointerDown={onPointerDown}
        onPointerUp={onPointerUp}
        role="button"
        tabIndex={0}
        aria-label="Resize sheet"
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            cycle();
          }
        }}
      >
        <span className="fl-handle-bar" aria-hidden />
      </div>
      <div className="fl-sheet-body">{children}</div>
      {pinned ? <div className="fl-sheet-pin">{pinned}</div> : null}
    </div>
  );
}
