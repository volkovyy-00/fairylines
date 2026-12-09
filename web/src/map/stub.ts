/**
 * Logging stub of contracts/design/map-api.ts. Shipped by 7.1 at M0;
 * 7.8 replaces this file with the real MapLibre implementation.
 */

import type {
  BlockTarget,
  Bounds,
  DataMode,
  LatLon,
  MapApi,
  MapEvents,
  MapJam,
  MapMode,
  Padding,
  Selection,
  SnowdriftInput,
  Topology,
  VehicleFrame,
} from "../../../contracts/design/map-api";

function log(method: string, ...args: unknown[]): void {
  console.log(`[map:stub] ${method}`, ...args);
}

export function createMap(
  container: HTMLElement,
  opts: { mode: MapMode; pixelRatioCap?: number },
): MapApi {
  log("createMap", { mode: opts.mode, pixelRatioCap: opts.pixelRatioCap, el: container });

  const listeners = new Map<keyof MapEvents, Set<(payload: never) => void>>();
  let topology: Topology | null = null;
  const pending: Array<() => void> = [];
  let ready = false;

  const runOrQueue = (fn: () => void): void => {
    if (ready) fn();
    else pending.push(fn);
  };

  const api: MapApi = {
    topology: () => topology,
    setVehicles: (frame: VehicleFrame, o: { slideMs: number }) =>
      runOrQueue(() => log("setVehicles", frame, o)),
    setJams: (jams: MapJam[]) => runOrQueue(() => log("setJams", jams)),
    setSnowdrift: (input: SnowdriftInput | null) =>
      runOrQueue(() => log("setSnowdrift", input)),
    setBlock: (target: BlockTarget | null) => runOrQueue(() => log("setBlock", target)),
    setSelection: (sel: Selection) => runOrQueue(() => log("setSelection", sel)),
    setDataMode: (mode: DataMode) => runOrQueue(() => log("setDataMode", mode)),
    setReducedMotion: (on: boolean) => runOrQueue(() => log("setReducedMotion", on)),
    fitStop: (areaKey: string, padding: Padding) =>
      runOrQueue(() => log("fitStop", areaKey, padding)),
    fitNetwork: (padding: Padding) => runOrQueue(() => log("fitNetwork", padding)),
    fitBounds: (bounds: Bounds, padding: Padding, maxZoom?: number) =>
      runOrQueue(() => log("fitBounds", bounds, padding, maxZoom)),
    flyTo: (center: LatLon, zoom: number) => runOrQueue(() => log("flyTo", center, zoom)),
    pause: () => log("pause"),
    resume: () => log("resume"),
    on: (event, cb) => {
      let set = listeners.get(event);
      if (!set) {
        set = new Set();
        listeners.set(event, set);
      }
      set.add(cb as (payload: never) => void);
      return () => {
        set!.delete(cb as (payload: never) => void);
      };
    },
    destroy: () => {
      log("destroy");
      listeners.clear();
      topology = null;
      pending.length = 0;
      ready = false;
    },
  };

  queueMicrotask(() => {
    ready = true;
    topology = { stops: [], edges: [] };
    while (pending.length) pending.shift()?.();
    const set = listeners.get("ready");
    if (set) {
      for (const cb of set) cb(undefined as never);
    }
  });

  return api;
}

export type { MapApi, MapMode };
