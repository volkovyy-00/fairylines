/**
 * Real MapLibre map (7.8). Replaces the M0 logging stub.
 * Callers (7.9 / 7.12) keep importing createMap from this module.
 */

export { createMap } from './createMap';
export type { MapApi, MapMode } from '../../../contracts/design/map-api';
