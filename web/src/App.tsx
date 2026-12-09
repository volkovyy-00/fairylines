import type { ComponentType, ReactNode } from "react";

import { createMap } from "./map/stub";
import { PhoneApp } from "./phone";

/**
 * M0 named slots. 7.9 owns this file: mounts phone/panels and L10 rewind.
 * Both use web/src/data/clock.ts (sole reader/writer of t, jam, x, block, min).
 *
 * L10 exports from web/src/rewind/index.ts. Until that lane merges, rewind
 * slots stay empty (we must not create L10's files). When rewind/index.ts
 * exists, import { RewindFull, RewindHalf } from "./rewind" and pass below.
 */
export type AppSlots = {
  /** L10 Full-sheet: doors + whole-recording track. */
  rewindFull?: ReactNode;
  /** L10 Half-sheet REPLAY: Time of day + Play. */
  rewindHalf?: ReactNode;
  /** STRETCH S9 desktop panels. */
  panels?: ReactNode;
};

type RewindModule = {
  RewindFull?: ComponentType;
  RewindHalf?: ComponentType;
  default?: ComponentType;
};

/** Soft-resolve L10 without creating its folder. Always null until rewind exists. */
function loadRewindSlots(): { full: ReactNode; half: ReactNode } {
  // Static optional: Vite/tsc cannot resolve a missing ./rewind. L9 mounts
  // via props; coordinator merges L10 then we add `import * as rewind from "./rewind"`.
  const rewind = null as RewindModule | null;
  if (!rewind) return { full: null, half: null };
  const Full = rewind.RewindFull ?? rewind.default;
  const Half = rewind.RewindHalf;
  return {
    full: Full ? <Full /> : null,
    half: Half ? <Half /> : null,
  };
}

export function App({ rewindFull, rewindHalf, panels }: AppSlots = {}) {
  const soft = loadRewindSlots();
  const full = rewindFull ?? soft.full;
  const half = rewindHalf ?? soft.half;

  return (
    <div className="app">
      <PhoneApp createMap={createMap} rewindFull={full} rewindHalf={half} />
      <section className="slot-panels" data-slot="panels" aria-label="Panels">
        {panels}
      </section>
    </div>
  );
}

export default App;
