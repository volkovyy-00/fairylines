// contracts/design/map-api.ts : the ONLY way web code talks to the map. Frozen at M0.
// Owner of the implementation: 7.8 (web/src/map/). Callers: 7.9 phone, 7.12 rewinder.
// Scaffold 7.1 ships web/src/map/stub.ts implementing MapApi with console.log, at M0.

export type LatLon = { lat: number; lon: number };            // e.g. { lat: 50.0755, lon: 14.4378 }
export type Padding = { top: number; right: number; bottom: number; left: number }; // px, e.g. { top: 60, right: 16, bottom: 420, left: 16 }
export type Bounds = { sw: LatLon; ne: LatLon };              // e.g. { sw: {lat:50.07, lon:14.43}, ne: {lat:50.08, lon:14.45} }
export type MapMode = 'phone' | 'desktop';                    // style mode of contracts/design/maplibre-presets.json
export type DataMode = 'LIVE' | 'REPLAY';                     // same words as the live file `mode`
export type VehicleState = 'MOVING' | 'STANDING' | 'STALLED' | 'NO_SIGNAL'; // judged by 7.9/7.12 (STANDING only in LIVE), drawn by 7.8

export interface MapVehicle {
  vehicle_id: string;          // "service-0-9315"
  line: string;                // "22" (route_id without the leading L, see contracts/conventions.md)
  lat: number;                 // 50.07571, last fix
  lon: number;                 // 14.41887, last fix
  bearing: number | null;      // 112, degrees; null in REPLAY (chunks carry none), the map then uses the movement direction
  state: VehicleState;         // "MOVING"; "STALLED" for members of an open jam
}
export interface VehicleFrame {
  mode: DataMode;              // "LIVE"
  ts: string;                  // "2026-12-09T13:41:20+01:00", ISO Prague
  vehicles: MapVehicle[];      // trams only; buses are never passed
  flags: { vehicle_id: string; line: string; kind: 'lone_tram' }[]; // lone-tram marker (row 5); [] when none
}
export interface MapJam {
  jam_id: string;              // "U163Z2P>U237Z1P@20261209T124500Z"
  edge: string;                // "U163Z2P>U237Z1P" (the jam_key)
  severity: 'minor' | 'major' | 'critical'; // "major", the highest level reached (contracts/severity.md); the mark looks the same for every level
  lat: number; lon: number;    // 50.07571, 14.41887: where the head tram stands; if edge is not in today's topology the map draws the mark at this point only (no red stretch)
  area_name: string;           // "Karlovo náměstí", label under the jam mark
  member_ids: string[];        // vehicle_ids drawn STALLED
  state: 'open' | 'clearing' | 'cleared'; // "open"; from LiveJam.state: INCIDENT and GROWING = open, CLEARING = clearing, CLEARED = cleared.
                               // A jam opened from its per-jam file (a replay jam, the featured jam) is passed 'open' for as long as it is selected or featured, although its t_clear is set, so its red stretch is drawn (docs/SPEC.md 6c, "an opened past jam"); only a LiveJam with state CLEARED is passed 'cleared'.
                               // A cleared jam is drawn as a normal wire: no red stretch, no pulse (docs/design/DESIGN.md, the Gold Rule)
}
export interface SnowdriftStep {
  plus_min: number;            // 10 (one of 0,10,20,30 for a jam forecast; 0..60 for a closure)
  edges: { edge: string; held: number | null; plus_min: number }[]; // held = trams held on that edge (null for a jam forecast: plain ids); plus_min = the first step at which the queue reaches this edge, one of 0,10,20,30 (a closure rounds its minute up to 10, 20 or 30; minutes 31-60 give 30), e.g. { edge: "U163Z2P>U237Z1P", held: null, plus_min: 10 }; the width comes from plus_min (maplibre-presets.json)
  held: number;                // 7, trams held in total at this step
  lines: string[];             // ["18","22"]
}
export interface SnowdriftInput {
  source: 'forecast' | 'closure';    // "closure": a visitor's block (openapi ClosureFrame); "forecast": a jam's ForecastFrame (incident.json)
  blocked_edges: string[];     // ["U163Z2P>U237Z1P"]
  step: SnowdriftStep;         // the frame of the moment drawn (forecast: frame +30; closure: the frame at the slider minute). A frame is the queue AT that minute, not a sum of earlier frames (contracts/capacity.yaml frame_definitions): step.edges, step.held and step.lines are that frame's own, and each edge's plus_min is the first frame at or before that moment in which it appears. Example: closure of 10 min, slider at 40: only the edges still queued at minute 40 are drawn
  labels: { plus_min: number; held: number; edge: string }[]; // e.g. [{ plus_min: 10, held: 3, edge: "U163Z2P>U237Z1P" }, ...]: one label per step 10, 20, 30 at or before the moment drawn, held = held of that frame; edge = the label's anchor, the edge of that frame whose from stop is farthest (straight line, topology stops) from the from stop of blocked_edges[0] (for a stop-area block: the first edge of the closure response's blocked_edges); a label is drawn only while its edge is in step.edges, at that edge's midpoint
}
export type BlockTarget =
  | { kind: 'edge'; key: string }         // key = Edge id, "U163Z2P>U237Z1P"
  | { kind: 'stop_area'; key: string };   // key = Stop.area_key, "area:U1019Z1P" (already contains the prefix)
export type Selection = { kind: 'jam'; id: string } | { kind: 'stop'; id: string } | null; // jam id = jam_id; stop id = area_key

export interface MapEvents {
  ready: undefined;                                   // first style + topology drawn
  unavailable: { reason: string };                    // WebGL or tiles failed, e.g. "webgl"
  'tap-stop': { stop_id: string; area_key: string };  // bulb within 20 px
  'tap-edge': { edge: string };                       // cable
  'tap-jam': { jam_id: string };                      // stuck tram or jammed stretch within 20 px, e.g. { jam_id: "U163Z2P>U237Z1P@20261209T124500Z" }
  'tap-empty': undefined;                             // a tap that hit nothing; x-invented: the phone may clear the selection
  degraded: { fps: number };                          // frame rate fell, phone may lower detail
}
// The parts of GET /api/topology (derived.json SegmentGraph) the callers may read, e.g. stops[i] = { id: "U1019Z1P", name: "<stop name>", area_key: "area:U1019Z1P", lat: 50.0755, lon: 14.4378 } (illustrative values); edges[i].id = "U163Z2P>U237Z1P".
export interface Topology { stops: { id: string; name: string; area_key: string; lat: number; lon: number }[]; edges: { id: string; from: string; to: string; from_name: string; to_name: string; lines: string[] }[]; }

export interface MapApi {
  topology(): Topology | null;                        // null until `ready`; geometry is NOT exposed
  setVehicles(frame: VehicleFrame, opts: { slideMs: number }): void; // slideMs = 10000 live; 10000 / speed in replay
  setJams(jams: MapJam[]): void;                      // [] clears
  setSnowdrift(input: SnowdriftInput | null): void;   // null clears
  setBlock(target: BlockTarget | null): void;         // the dead-bulb / ruby-dash drawing
  setSelection(sel: Selection): void;                 // draws the select ring, e.g. { kind: 'jam', id: "U163Z2P>U237Z1P@20261209T124500Z" }; null clears
  setDataMode(mode: DataMode): void;                  // "REPLAY": the lone-tram flag is live only and no STANDING is drawn (bulb-sprite.md, openapi "Vehicle states")
  setReducedMotion(on: boolean): void;                // true under prefers-reduced-motion: durations 0 ms, jam steady red, snow off (docs/design/DESIGN.md)
  fitStop(areaKey: string, padding: Padding): void;   // box 0.006° wide x 0.004° high, 700 ms
  fitNetwork(padding: Padding): void;                 // frames the whole tram network, with the sheet height as bottom padding
  fitBounds(bounds: Bounds, padding: Padding, maxZoom?: number): void;  // frames bounds, e.g. a jam's stretch, 700 ms; maxZoom caps the zoom, e.g. 13 for the launch call; omitted = no cap
  flyTo(center: LatLon, zoom: number): void;          // e.g. flyTo({ lat: 50.0755, lon: 14.4378 }, 15)
  pause(): void; resume(): void;                      // stop / restart drawing; x-invented: e.g. while the tab is hidden
  on<K extends keyof MapEvents>(event: K, cb: (payload: MapEvents[K]) => void): () => void; // returns unsubscribe
  destroy(): void;                                    // x-invented: removes the map and every listener; the MapApi is unusable after it
}
// Calls made before `ready` are queued and applied in order. Unknown ids are ignored, never thrown.
// opts.pixelRatioCap: highest devicePixelRatio drawn, e.g. 2 on a phone; x-invented: omitted = the device's own ratio.
export declare function createMap(container: HTMLElement, opts: { mode: MapMode; pixelRatioCap?: number }): MapApi;
