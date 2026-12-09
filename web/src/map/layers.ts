import type { Map as MlMap } from 'maplibre-gl';
import { paint, presets } from './style';
import { toLngLat } from './coords';
import { geomToLineString } from './geo';
import { marketsGeoJSON } from './markets';
import type { FillerBulb, StopBulb, TopoEdge } from './types';
import { uniqueWires } from './bulbs';

import type { FeatureCollection } from './geojson';
const emptyFc = (): FeatureCollection => ({ type: 'FeatureCollection', features: [] });

export const SRC = {
  wires: 'fl-wires',
  fillers: 'fl-fillers',
  stops: 'fl-stops',
  jamLines: 'fl-jam-lines',
  jamBulbs: 'fl-jam-bulbs',
  blownBulbs: 'fl-blown-bulbs',
  snow: 'fl-snow',
  queue: 'fl-queue',
  queueHeld: 'fl-queue-held',
  deadLines: 'fl-dead-lines',
  deadBulbs: 'fl-dead-bulbs',
  blockMark: 'fl-block-mark',
  trams: 'fl-trams',
  stalled: 'fl-stalled',
  flags: 'fl-flags',
  select: 'fl-select',
  markets: 'fl-markets',
  snowLabels: 'fl-snow-labels',
} as const;

/** Red/white blown bulb radius: scales with jam count; featured is larger. */
function blownRadiusExpr(): unknown {
  const byCount = (base: number) => [
    '*',
    base,
    [
      'case',
      ['==', ['get', 'featured'], 1],
      2.35,
      [
        'min',
        2.2,
        ['+', 0.85, ['*', 0.35, ['max', 1, ['to-number', ['get', 'count']]]]],
      ],
    ],
  ];
  return [
    'interpolate',
    ['exponential', 1.6],
    ['zoom'],
    10,
    byCount(2.8),
    13,
    byCount(4.2),
    16,
    byCount(8.4),
  ];
}

/** Layer order (DESIGN.md): wire → jam → fillers → stops → snow → jam bulbs → queue → dead → trams → select → markets. */
export function addFairySourcesAndLayers(map: MlMap): void {
  const add = (id: string, data: FeatureCollection = emptyFc()) => {
    map.addSource(id, { type: 'geojson', data, promoteId: 'id' });
  };
  add(SRC.wires);
  add(SRC.jamLines);
  add(SRC.fillers);
  add(SRC.stops);
  add(SRC.snow);
  add(SRC.jamBulbs);
  add(SRC.blownBulbs);
  add(SRC.queue);
  add(SRC.queueHeld);
  add(SRC.deadLines);
  add(SRC.deadBulbs);
  add(SRC.blockMark);
  add(SRC.trams);
  add(SRC.stalled);
  add(SRC.flags);
  add(SRC.select);
  add(SRC.markets, marketsGeoJSON());
  add(SRC.snowLabels);

  const L = (
    id: string,
    source: string,
    type: 'line' | 'circle' | 'symbol',
    paintProps: Record<string, unknown>,
    extra: Record<string, unknown> = {},
  ) => {
    map.addLayer({
      id,
      type,
      source,
      paint: paintProps as never,
      ...extra,
    } as never);
  };

  L('fl-string-wire', SRC.wires, 'line', paint('stringWire'));
  L('fl-jam-glow', SRC.jamLines, 'line', paint('jamGlow'), {
    filter: ['==', ['get', 'kind'], 'jam'],
  });
  L('fl-jam-wire', SRC.jamLines, 'line', paint('jamWire'), {
    filter: ['==', ['get', 'kind'], 'jam'],
  });
  L('fl-filler', SRC.fillers, 'circle', paint('fillerBulb'), {
    filter: ['==', ['get', 'role'], 'filler'],
  });
  // Hidden stops (below minZoom) drawn as fillers via role=filler-stop
  L('fl-filler-stop', SRC.stops, 'circle', paint('fillerBulb'), {
    filter: ['==', ['get', 'role'], 'filler-stop'],
  });
  L('fl-stop-halo', SRC.stops, 'circle', paint('stopHalo'), {
    filter: ['==', ['get', 'role'], 'stop'],
  });
  L('fl-stop-bulb', SRC.stops, 'circle', paint('stopBulb'), {
    filter: ['==', ['get', 'role'], 'stop'],
  });
  L('fl-snowdrift', SRC.snow, 'line', paint('snowdrift'));
  L('fl-jam-halo', SRC.jamBulbs, 'circle', paint('jamHalo'), {
    filter: ['all', ['==', ['get', 'kind'], 'jam'], ['!=', ['get', 'out'], 1]],
  });
  L('fl-jam-bulb', SRC.jamBulbs, 'circle', paint('jamBulb'), {
    filter: ['==', ['get', 'kind'], 'jam'],
  });
  // REPLAY: red/white bulbs for jams open at the replayed clock.
  L('fl-blown-halo', SRC.blownBulbs, 'circle', {
    'circle-radius': [
      'interpolate',
      ['exponential', 1.6],
      ['zoom'],
      10,
      ['*', 6, ['min', 2.2, ['+', 0.8, ['*', 0.3, ['get', 'count']]]]],
      13,
      ['*', 9, ['min', 2.2, ['+', 0.8, ['*', 0.3, ['get', 'count']]]]],
      16,
      ['*', 16, ['min', 2.2, ['+', 0.8, ['*', 0.3, ['get', 'count']]]]],
    ],
    'circle-color': '#FF2740',
    'circle-opacity': 0.28,
    'circle-blur': 0.85,
  });
  L('fl-blown-bulb', SRC.blownBulbs, 'circle', {
    'circle-radius': blownRadiusExpr(),
    'circle-color': '#FFFFFF',
    'circle-stroke-color': '#FF2740',
    'circle-stroke-width': [
      'interpolate',
      ['exponential', 1.6],
      ['zoom'],
      10,
      1.4,
      13,
      2,
      16,
      3.2,
    ],
    'circle-opacity': 1,
  });
  L(
    'fl-blown-label',
    SRC.blownBulbs,
    'symbol',
    {
      'text-color': '#FFD0D6',
      'text-halo-color': '#030408',
      'text-halo-width': 1.6,
      'text-opacity': 1,
    },
    {
      filter: ['==', ['to-number', ['get', 'featured']], 1],
      layout: {
        'text-field': ['get', 'label'],
        'text-size': 13,
        'text-font': ['Noto Sans Regular'],
        'text-offset': [1.4, 0],
        'text-anchor': 'left',
        'text-max-width': 28,
        'text-allow-overlap': true,
        'text-ignore-placement': true,
      },
    },
  );
  // WHAT-IF modelled queue: bright red glow (owner UX), length = queue_m.
  // line-cap / line-join are layout props (MapLibre), not paint.
  L(
    'fl-queue-glow',
    SRC.queue,
    'line',
    {
      'line-color': '#FF2740',
      'line-width': [
        'interpolate',
        ['exponential', 1.6],
        ['zoom'],
        10,
        14,
        13,
        22,
        16,
        40,
      ],
      'line-blur': [
        'interpolate',
        ['exponential', 1.6],
        ['zoom'],
        10,
        12,
        13,
        18,
        16,
        36,
      ],
      'line-opacity': 0.78,
    },
    { layout: { 'line-cap': 'round', 'line-join': 'round' } },
  );
  L(
    'fl-queue',
    SRC.queue,
    'line',
    {
      'line-color': '#FF6B7D',
      'line-width': [
        'interpolate',
        ['exponential', 1.6],
        ['zoom'],
        10,
        4.2,
        13,
        6,
        16,
        12.6,
      ],
      'line-opacity': 0.95,
    },
    { layout: { 'line-cap': 'round', 'line-join': 'round' } },
  );
  L('fl-queue-held', SRC.queueHeld, 'circle', {
    'circle-radius': [
      'interpolate',
      ['exponential', 1.6],
      ['zoom'],
      10,
      2.2,
      13,
      3.2,
      16,
      6.4,
    ],
    'circle-color': '#7A1524',
    'circle-stroke-color': '#FF2740',
    'circle-stroke-width': [
      'interpolate',
      ['exponential', 1.6],
      ['zoom'],
      10,
      0.8,
      13,
      1.2,
      16,
      2,
    ],
    'circle-opacity': 0.85,
  });
  L('fl-dead-under', SRC.deadLines, 'line', paint('cableSeveredUnder'));
  L('fl-dead-dash', SRC.deadLines, 'line', paint('cableSevered'));
  L('fl-dead-bulb', SRC.deadBulbs, 'circle', paint('deadBulb'));
  L(
    'fl-block-x',
    SRC.blockMark,
    'symbol',
    {
      'text-color': '#FF2740',
      'text-halo-color': '#030408',
      'text-halo-width': 1.4,
      'text-opacity': 1,
    },
    {
      layout: {
        'text-field': '✕',
        'text-size': 18,
        'text-font': ['Noto Sans Regular'],
        'text-allow-overlap': true,
        'text-ignore-placement': true,
      },
    },
  );
  L('fl-tram-halo', SRC.trams, 'circle', paint('tramHalo'), {
    filter: ['all', ['==', ['get', 'state'], 'MOVING'], ['==', ['get', 'k'], 0]],
  });
  L('fl-tram', SRC.trams, 'circle', paint('tram'), {
    filter: ['==', ['get', 'state'], 'MOVING'],
  });
  L('fl-tram-standing', SRC.trams, 'circle', paint('vehicleStanding'), {
    filter: ['==', ['get', 'state'], 'STANDING'],
  });
  L('fl-tram-nosignal', SRC.trams, 'circle', paint('vehicleNoSignal'), {
    filter: ['==', ['get', 'state'], 'NO_SIGNAL'],
  });
  L('fl-stalled-halo', SRC.stalled, 'circle', paint('vehicleStalledHalo'));
  L('fl-stalled', SRC.stalled, 'circle', paint('vehicleStalled'));
  L('fl-tram-flag', SRC.flags, 'circle', paint('tramFlag'));
  L('fl-select', SRC.select, 'circle', paint('selectRing'));
  L('fl-market', SRC.markets, 'circle', paint('lantern'));
  L('fl-market-label', SRC.markets, 'symbol', {}, {
    minzoom: 13.5,
    layout: {
      'text-field': ['get', 'name'],
      'text-size': 11,
      'text-font': ['Noto Sans Regular'],
      'text-offset': [0, 1.2],
      'text-anchor': 'top',
    },
    paint: {
      'text-color': '#9AA6BF',
      'text-halo-color': '#030408',
      'text-halo-width': 1,
    },
  });
  L(
    'fl-snow-label',
    SRC.snowLabels,
    'symbol',
    {
      'text-color': [
        'case',
        ['==', ['get', 'kind'], 'stuck'],
        '#FFD0D6',
        '#E8F7FF',
      ],
      'text-halo-color': '#030408',
      'text-halo-width': 2.2,
    },
    {
      layout: {
        'text-field': ['get', 'label'],
        'text-size': [
          'case',
          ['==', ['get', 'kind'], 'stuck'],
          16,
          15,
        ],
        'text-font': ['Noto Sans Regular'],
        'text-offset': [
          'case',
          ['==', ['get', 'kind'], 'stuck'],
          ['literal', [0, -1.4]],
          ['literal', [0, -1.1]],
        ],
        'text-allow-overlap': true,
      },
    },
  );

  void presets;
}

export function setSourceData(map: MlMap, id: string, data: FeatureCollection): void {
  const src = map.getSource(id) as { setData?: (d: FeatureCollection) => void } | undefined;
  src?.setData?.(data);
}

export function wiresFC(edges: TopoEdge[]): FeatureCollection {
  return {
    type: 'FeatureCollection',
    features: uniqueWires(edges).map((w) => ({
      type: 'Feature',
      id: w.id,
      properties: { id: w.id },
      geometry: { type: 'LineString', coordinates: geomToLineString(w.geom) },
    })),
  };
}

export function stopsFC(bulbs: StopBulb[], zoom: number): FeatureCollection {
  return {
    type: 'FeatureCollection',
    features: bulbs.map((b) => {
      const show = zoom >= b.minZoom;
      return {
        type: 'Feature' as const,
        id: b.id,
        properties: {
          id: b.id,
          area_key: b.area_key,
          name: b.name,
          rank: b.rank,
          stop_id: b.stop_ids[0],
          role: show ? 'stop' : 'filler-stop',
        },
        geometry: { type: 'Point' as const, coordinates: toLngLat(b.lat, b.lon) },
      };
    }),
  };
}

export function fillersFC(fillers: FillerBulb[]): FeatureCollection {
  return {
    type: 'FeatureCollection',
    features: fillers.map((f) => ({
      type: 'Feature' as const,
      id: f.id,
      properties: { id: f.id, edge: f.edge, role: 'filler' },
      geometry: { type: 'Point' as const, coordinates: toLngLat(f.lat, f.lon) },
    })),
  };
}
