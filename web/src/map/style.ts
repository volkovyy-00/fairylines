import { layers, namedFlavor } from '@protomaps/basemaps';
import { tokens } from './tokens';
import presetsJson from './presets';
import type { MapMode } from './api-types';

export type StyleLayer = {
  id: string;
  type: string;
  filter?: unknown;
  layout?: Record<string, unknown>;
  paint?: Record<string, unknown>;
  source?: string;
  'source-layer'?: string;
  minzoom?: number;
  maxzoom?: number;
};

const B = tokens.basemap;

export type BuiltStyle = {
  style: {
    version: 8;
    glyphs: string;
    sprite: string;
    sources: Record<string, unknown>;
    layers: StyleLayer[];
  };
  labelLayers: StyleLayer[];
};

/** Override black flavour colours from tokens; map Italic → Regular. */
export function buildBasemapStyle(origin: string, _mode: MapMode): BuiltStyle {
  const base = namedFlavor('black');
  const flavor = {
    ...base,
    background: B.earth,
    earth: B.earth,
    park_a: B.landuse,
    park_b: B.landuse,
    hospital: B.landuse,
    industrial: B.landuse,
    school: B.landuse,
    wood_a: B.landuse,
    wood_b: B.landuse,
    pedestrian: B.landuse,
    scrub_a: B.landuse,
    scrub_b: B.landuse,
    glacier: B.landuse,
    sand: B.landuse,
    beach: B.landuse,
    aerodrome: B.landuse,
    runway: B.roadMajor,
    water: B.water,
    zoo: B.landuse,
    military: B.landuse,
    pier: B.earth,
    buildings: B.earth,
    minor_service_casing: B.roadCasing,
    minor_casing: B.roadCasing,
    link_casing: B.roadCasing,
    major_casing_late: B.roadCasing,
    highway_casing_late: B.roadCasing,
    major_casing_early: B.roadCasing,
    highway_casing_early: B.roadCasing,
    other: B.roadMinor,
    minor_service: B.roadMinor,
    minor_a: B.roadMinor,
    minor_b: B.roadMinor,
    link: B.roadMinor,
    major: B.roadMajor,
    highway: B.roadMajor,
    railway: B.rail,
    boundaries: B.boundary,
    tunnel_other_casing: B.roadCasing,
    tunnel_minor_casing: B.roadCasing,
    tunnel_link_casing: B.roadCasing,
    tunnel_major_casing: B.roadCasing,
    tunnel_highway_casing: B.roadCasing,
    tunnel_other: B.roadMinor,
    tunnel_minor: B.roadMinor,
    tunnel_link: B.roadMinor,
    tunnel_major: B.roadMajor,
    tunnel_highway: B.roadMajor,
    bridges_other_casing: B.roadCasing,
    bridges_minor_casing: B.roadCasing,
    bridges_link_casing: B.roadCasing,
    bridges_major_casing: B.roadCasing,
    bridges_highway_casing: B.roadCasing,
    bridges_other: B.roadMinor,
    bridges_minor: B.roadMinor,
    bridges_link: B.roadMinor,
    bridges_major: B.roadMajor,
    bridges_highway: B.roadMajor,
    roads_label_minor: B.text,
    roads_label_minor_halo: B.textHalo,
    roads_label_major: B.text,
    roads_label_major_halo: B.textHalo,
    ocean_label: B.text,
    subplace_label: B.text,
    subplace_label_halo: B.textHalo,
    city_label: B.text,
    city_label_halo: B.textHalo,
    state_label: B.text,
    state_label_halo: B.textHalo,
    country_label: B.text,
    address_label: B.text,
    address_label_halo: B.textHalo,
  };

  const all = layers('protomaps', flavor, { lang: 'en' }) as StyleLayer[];
  const baseLayers: StyleLayer[] = [];
  const labelLayers: StyleLayer[] = [];
  for (const layer of all) {
    remapFonts(layer);
    if (layer.type === 'symbol') labelLayers.push(layer);
    else baseLayers.push(layer);
  }

  return {
    style: {
      version: 8,
      glyphs: `${origin}/fonts/{fontstack}/{range}.pbf`,
      sprite: `${origin}/sprites/v4/black`,
      sources: {
        protomaps: {
          type: 'vector',
          url: `pmtiles://${origin}/prague.pmtiles`,
          attribution:
            '<a href="https://www.openstreetmap.org/copyright" target="_blank">© OpenStreetMap</a>',
        },
      },
      layers: baseLayers,
    },
    labelLayers,
  };
}

function remapFonts(layer: StyleLayer): void {
  const layout = layer.layout;
  if (!layout || !('text-font' in layout)) return;
  layout['text-font'] = rewriteFontExpr(layout['text-font']);
}

function rewriteFontExpr(expr: unknown): unknown {
  if (typeof expr === 'string') {
    return expr === 'Noto Sans Italic' ? 'Noto Sans Regular' : expr;
  }
  if (Array.isArray(expr)) return expr.map((x) => rewriteFontExpr(x));
  return expr;
}

/** Paint props from presets (CORE only). */
export function paint(name: string): Record<string, unknown> {
  const p = (presetsJson as Record<string, unknown>)[name];
  if (!p || typeof p !== 'object' || Array.isArray(p)) return {};
  return { ...(p as Record<string, unknown>) };
}

export const presets = presetsJson;
