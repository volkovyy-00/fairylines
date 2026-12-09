export type HonestyLineProps = {
  text: string | null;
};

/** Gap / before-first honesty string under the tracks. */
export function HonestyLine({ text }: HonestyLineProps) {
  return (
    <div className="fl-rewind__honesty" role="status" aria-live="polite">
      {text ?? ''}
    </div>
  );
}
