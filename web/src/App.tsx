import { useEffect, type ReactNode } from "react";

import { createMap } from "./map/stub";
import { PhoneApp, PhoneErrorBoundary } from "./phone";

/**
 * 7.9 owns App: mounts phone/panels and L10 rewind into named slots.
 * PhoneApp wires RewinderFull / RewinderHalf (web/src/rewind) into
 * data-slot="rewind-full" and data-slot="rewind-half".
 * Both use web/src/data/clock.ts (sole reader/writer of t, jam, x, block, min).
 * PhoneErrorBoundary keeps a map + "data hiccup" note if PhoneApp crashes
 * (never an empty black #root).
 */
export type AppSlots = {
  /** STRETCH S9 desktop panels. */
  panels?: ReactNode;
};

/** Quiet favicon.ico spam on every history.replaceState during playback. */
function useQuietFavicon() {
  useEffect(() => {
    if (document.querySelector('link[rel="icon"]')) return;
    const link = document.createElement("link");
    link.rel = "icon";
    link.href = "data:,";
    document.head.appendChild(link);
  }, []);
}

export function App({ panels }: AppSlots = {}) {
  useQuietFavicon();
  return (
    <div className="app">
      <PhoneErrorBoundary createMap={createMap}>
        <PhoneApp createMap={createMap} />
      </PhoneErrorBoundary>
      <section className="slot-panels" data-slot="panels" aria-label="Panels">
        {panels}
      </section>
    </div>
  );
}

export default App;
