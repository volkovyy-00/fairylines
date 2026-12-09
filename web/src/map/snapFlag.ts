/**
 * Kill switch for tram snap-to-tracks.
 * Default ON. URL `?snap=0` (or off/false/no) turns it off without a redeploy.
 * Flip SNAP_TRAMS_DEFAULT to false and redeploy if phone is not smooth by 16:10.
 */

/** Compile-time / redeploy default. Owner: OFF if snap is not smooth on phone. */
export const SNAP_TRAMS_DEFAULT = true;

function parseSnapParam(raw: string | null): boolean | null {
  if (raw === null || raw === '') return null;
  const v = raw.trim().toLowerCase();
  if (v === '0' || v === 'false' || v === 'off' || v === 'no') return false;
  if (v === '1' || v === 'true' || v === 'on' || v === 'yes') return true;
  return null;
}

/** Whether tram dots should snap to network geometry. */
export function snapTramsEnabled(
  search: string = typeof window !== 'undefined' ? window.location.search : '',
): boolean {
  const q = new URLSearchParams(search.startsWith('?') ? search.slice(1) : search);
  const parsed = parseSnapParam(q.get('snap'));
  return parsed === null ? SNAP_TRAMS_DEFAULT : parsed;
}
