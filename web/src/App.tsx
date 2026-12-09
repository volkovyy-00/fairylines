import type { ReactNode } from "react";

/**
 * M0 shell with named slots. After M0, 7.9 owns this file and mounts
 * phone/panels (and L10 rewind) into these slots; both use clock.ts.
 */
export type AppSlots = {
  /** Full-bleed map host (7.8 via createMap). */
  map?: ReactNode;
  /** Status line / clock badge / counters. */
  hud?: ReactNode;
  /** Phone bottom sheet (7.9); mounts rewinder (7.12). */
  phone?: ReactNode;
  /** Desktop / extra panels (7.9). */
  panels?: ReactNode;
};

export function App({ map, hud, phone, panels }: AppSlots) {
  return (
    <div className="app">
      <section className="slot-map" data-slot="map" aria-label="Map">
        {map ?? <div id="map-root" className="map-root" />}
      </section>
      <section className="slot-hud" data-slot="hud" aria-label="Status">
        {hud}
      </section>
      <section className="slot-phone" data-slot="phone" aria-label="Phone sheet">
        {phone}
      </section>
      <section className="slot-panels" data-slot="panels" aria-label="Panels">
        {panels}
      </section>
    </div>
  );
}

export default App;
