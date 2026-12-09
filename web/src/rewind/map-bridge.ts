/**
 * Minimal map surface the rewinder needs (subset of contracts/design/map-api.ts).
 * L9 passes the real MapApi from L8.
 */

export type RewindMapVehicle = {
  vehicle_id: string;
  line: string;
  lat: number;
  lon: number;
  bearing: number | null;
  state: 'MOVING' | 'STANDING' | 'STALLED' | 'NO_SIGNAL';
};

export type RewindMapApi = {
  setDataMode(mode: 'LIVE' | 'REPLAY'): void;
  setVehicles(
    frame: {
      mode: 'LIVE' | 'REPLAY';
      ts: string;
      vehicles: RewindMapVehicle[];
      flags: { vehicle_id: string; line: string; kind: 'lone_tram' }[];
    },
    opts: { slideMs: number },
  ): void;
};
