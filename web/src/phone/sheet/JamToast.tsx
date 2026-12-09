/** Brief REPLAY toast when a jam opens during playback. */

export type JamToastProps = {
  message: string | null;
};

export function JamToast({ message }: JamToastProps) {
  if (!message) return null;
  return (
    <div className="fl-toast" role="status" aria-live="polite">
      {message}
    </div>
  );
}
