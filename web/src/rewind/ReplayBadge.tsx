export type ReplayBadgeProps = {
  /** e.g. `REPLAY · 2 Dec 09:01 · 60×` from useRewind().badge */
  text: string | null;
  onBackToLive: () => void;
};

/** Status-line REPLAY badge + Back to live (SPEC 6e). */
export function ReplayBadge({ text, onBackToLive }: ReplayBadgeProps) {
  if (text == null) return null;
  return (
    <div className="fl-rewind" style={{ gap: 'var(--s-1)' }}>
      <div
        style={{
          color: 'var(--replay-text)',
          fontSize: 'var(--fs-14)',
          fontWeight: 'var(--fw-label)',
          letterSpacing: 'var(--ls-label)',
          textTransform: 'uppercase',
          lineHeight: 'var(--badge-h)',
        }}
      >
        {text}
      </div>
      <button
        type="button"
        onClick={onBackToLive}
        style={{
          alignSelf: 'flex-start',
          background: 'transparent',
          border: 0,
          color: 'var(--text)',
          fontFamily: 'var(--font-ui)',
          fontSize: 'var(--fs-17)',
          fontWeight: 'var(--fw-title)',
          padding: 0,
          cursor: 'pointer',
          minHeight: 'var(--tap)',
        }}
      >
        Back to live
      </button>
    </div>
  );
}
