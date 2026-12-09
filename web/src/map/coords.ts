/** Sole place that swaps lat/lon → MapLibre [lon, lat]. conventions.md Coordinates. */
export function toLngLat(lat: number, lon: number): [number, number] {
  return [lon, lat];
}
