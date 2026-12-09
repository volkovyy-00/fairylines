/**
 * Production path: gzip bytes → getJsonGz → decodeLiveFile (fetchLiveFile).
 * Bytes are the exact contents of fixtures/live/latest.json.gz (L1 wire sample:
 * columnar fields + v arrays). Inlined so tsc needs no @types/node / fs.
 * Never imported by the deployed app — test file only.
 */

import { afterEach, describe, expect, it, vi } from 'vitest';

import { decodeLiveFile, fetchLiveFile } from './api';
import { LIVE_FIELDS } from './types';
import { isTram } from './vehicleState';

/** fixtures/live/latest.json.gz (244 B gzip, columnar openapi live file). */
const FIXTURE_GZ_B64 =
  'H4sICEEqGWsC/2xhdGVzdC5qc29uAE2PPU/DQAyG/4tXLpHt+8plY2DLgFAXVEWn0FzhpNCgJI1aIf47LmTo8ui1ZT+yv2GZoQZGdgVxgbwjrNHWiA9IQlDwOfZJRl6enpvHV6mPOQ29LO1hTR/5MKSYe2lP43nZ4jLlr/80dMuN40n4lropn94l9WnornH+c12iHNAqWEW4hzlNaz6kAotg2chAQywkjkzOh8iOkAIoiyUhG28UmdJ4rSuvqMISVUBFPjh5SCO26l5ZcXX7p9Ek1BSJvBMjBjKbUVvnNqMnKyIrRuI7pW3bn19/kVMkNAEAAA==';

function fixtureGzBytes(): ArrayBuffer {
  const bin = atob(FIXTURE_GZ_B64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out.buffer;
}

async function gunzipJson(bytes: ArrayBuffer): Promise<{
  ts: string;
  mode: 'LIVE' | 'REPLAY';
  fields?: readonly string[];
  v: unknown[];
}> {
  const ds = new DecompressionStream('gzip');
  const stream = new Blob([bytes]).stream().pipeThrough(ds);
  const text = await new Response(stream).text();
  return JSON.parse(text) as {
    ts: string;
    mode: 'LIVE' | 'REPLAY';
    fields?: readonly string[];
    v: unknown[];
  };
}

describe('fetchLiveFile production path', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it('decodes fixtures/live/latest.json.gz through fetchLiveFile', async () => {
    const bytes = fixtureGzBytes();
    const head = new Uint8Array(bytes, 0, 2);
    expect(head[0]).toBe(0x1f);
    expect(head[1]).toBe(0x8b);

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        expect(url).toBe('/live/latest.json.gz');
        return new Response(bytes, {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }),
    );

    const file = await fetchLiveFile();
    expect(file.mode).toBe('REPLAY');
    expect(file.fields).toEqual([...LIVE_FIELDS]);
    expect(file.v.length).toBeGreaterThanOrEqual(2);
    for (const v of file.v) {
      expect(typeof v.vehicle_id).toBe('string');
      expect(typeof v.lat).toBe('number');
      expect(typeof v.lon).toBe('number');
      expect(Number.isFinite(v.fix_ts)).toBe(true);
    }
    // Same PhoneApp filter that black-screened on columnar rows.
    expect(() => file.v.filter((v) => isTram(v.vehicle_id))).not.toThrow();
    expect(file.v.filter((v) => isTram(v.vehicle_id)).length).toBeGreaterThan(0);
  });

  it('decodeLiveFile matches fetchLiveFile on the same fixture bytes', async () => {
    const bytes = fixtureGzBytes();
    const raw = await gunzipJson(bytes);
    expect(Array.isArray(raw.v[0])).toBe(true);

    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response(bytes, { status: 200 })),
    );
    const viaFetch = await fetchLiveFile();
    const viaDecode = decodeLiveFile(raw);
    expect(viaFetch).toEqual(viaDecode);
  });
});
