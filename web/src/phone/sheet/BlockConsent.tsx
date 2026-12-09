/** Small map popup: select a track, then confirm before WHAT-IF. */

export function BlockConsent(props: {
  label: string;
  onConfirm: () => void;
  onDismiss: () => void;
}) {
  const { label, onConfirm, onDismiss } = props;
  return (
    <div
      className="fl-block-consent"
      role="dialog"
      aria-label="Block this track?"
    >
      <p className="fl-block-consent-copy">
        {label} · Block this track?
      </p>
      <div className="fl-block-consent-actions">
        <button type="button" className="fl-block-consent-dismiss" onClick={onDismiss}>
          Cancel
        </button>
        <button type="button" className="fl-block-consent-go" onClick={onConfirm}>
          Block this track
        </button>
      </div>
    </div>
  );
}
