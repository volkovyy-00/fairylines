import type { ReactNode } from "react";

import { createMap } from "./map/stub";
import { PhoneApp } from "./phone";

/**
 * 7.9 owns App: mounts phone/panels and L10 rewind into named slots.
 * PhoneApp wires RewinderFull / RewinderHalf (web/src/rewind) into
 * data-slot="rewind-full" and data-slot="rewind-half".
 * Both use web/src/data/clock.ts (sole reader/writer of t, jam, x, block, min).
 */
export type AppSlots = {
  /** STRETCH S9 desktop panels. */
  panels?: ReactNode;
};

export function App({ panels }: AppSlots = {}) {
  return (
    <div className="app">
      <PhoneApp createMap={createMap} />
      <section className="slot-panels" data-slot="panels" aria-label="Panels">
        {panels}
      </section>
    </div>
  );
}

export default App;
