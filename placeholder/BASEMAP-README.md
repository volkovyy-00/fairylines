# Basemap assets (pre-day data, not app code)

The self-hosted basemap of `docs/SPEC.md` 6c and `contracts/components.md` 7.8, for MapLibre GL JS 6.20.0 + pmtiles 4.5.0 + @protomaps/basemaps 5.7.2 with `layers("protomaps", namedFlavor("black"), {lang:"en"})`. Built 4 Dec 2026.

| Path (served at the site root) | What | Size |
|---|---|---|
| `prague.pmtiles` | Prague vector tiles, z0-15, no `pois` and no `buildings` layer | 26,046,995 B (24.8 MiB); sha256 `4b8fcdd4c8532377fba005213f3487757368f3304afcf5ec6a29a8464fc6261d` |
| `fonts/{fontstack}/{range}.pbf` | MapLibre SDF glyphs, Noto Sans Regular and Medium, cut to Latin + Latin Ext-A | 12 files, 442.7 KB raw, 233.9 KB gzip -9 |
| `fonts/OFL.txt` | SIL Open Font License 1.1 (Noto Sans) | |
| `sprites/v4/black{,@2x}.{json,png}` | Protomaps sprite, black flavour | 14.4 KB |

Style URLs: `glyphs: "<origin>/fonts/{fontstack}/{range}.pbf"`, `sprite: "<origin>/sprites/v4/black"`, source `url: "pmtiles://<origin>/prague.pmtiles"`. Attribution must show © OpenStreetMap (ODbL); the archive metadata carries it.

## Source

- Tiles: Protomaps daily planet build `https://build.protomaps.com/20261203.pmtiles` (basemap tiles version 4.15.2, OSM replication time 2026-12-03T04:00:00Z, planetiler 0.10.2).
- Glyphs and sprites: `github.com/protomaps/basemaps-assets` at commit `028c18f713baecad011301ff7a69acc39bcc2ae7`.
- Bounding box: `14.21,49.93,14.72,50.19` (W,S,E,N). That is the OSM boundary of Praha (relation 435514: 14.2244-14.7068 E, 49.9419-50.1774 N) plus about 1 km. Checked to contain all 632 tram platforms of the PID GTFS of 4 Dec 2026 (37 tram routes; their own box is 14.2980-14.5480 E, 50.0022-50.1328 N) and all 10 points of `contracts/markets.geojson`.
- Tools: go-pmtiles 1.31.2 and tippecanoe 2.79.0 (Homebrew), Python 3.

## Commands

```bash
# 1. Cut Prague out of the planet (HTTP range reads, about 44 MB transferred)
pmtiles extract https://build.protomaps.com/20261203.pmtiles full.pmtiles \
  --bbox=14.21,49.93,14.72,50.19 --maxzoom=15          # 41.7 MiB, 2,434 tiles

# 2. Drop the POI and building layers. The pmtiles CLI has no layer filter, so tippecanoe's tile-join does it
#    (-pk: never skip a tile over 500 KB; the tile count stays 2,434)
tile-join -pk -f -L pois -L buildings \
  -A '<a href="https://www.openstreetmap.org/copyright" target="_blank">&copy; OpenStreetMap</a>' \
  -o prague.pmtiles full.pmtiles                       # 24.8 MiB

# 3. tile-join resets bounds to the world and rewrites metadata: copy them back from full.pmtiles
pmtiles show full.pmtiles --header-json > h.json     # then set center to [14.465, 50.06, 11]
pmtiles show full.pmtiles --metadata    > m.json     # then drop pois/buildings from vector_layers
pmtiles edit prague.pmtiles --header-json=h.json --metadata=m.json
pmtiles verify prague.pmtiles

# 4. Glyphs: download {0-255,256-511,8192-8447,8448-8703}.pbf of Noto Sans Regular and Medium
#    from basemaps-assets at the commit above, then trim each with trim_glyphs.py (below):
#      0-255      keep 0-FF                       (unchanged)
#      256-511    keep 100-17F                    (Latin Ext-A only: 128 KB -> 61 KB)
#      8192-8447  keep 2013-2014,2018-201E,2026   (dashes, quotes, ellipsis: "Hostivice – Jih")
#      8448-8703  keep 2160-216B,21D4             (Roman numerals: "Nad Kotlaskou Ⅲ")
#    then copy the folder "Noto Sans Regular" to "Noto Sans Italic" (see below).
python3 -I trim_glyphs.py "src/Noto Sans Regular/256-511.pbf" "fonts/Noto Sans Regular/256-511.pbf" 100-17F

# 5. Sprites: sprites/v4/black.json, black.png, black@2x.json, black@2x.png from the same commit, unchanged.
```

<details><summary><code>trim_glyphs.py</code> (keeps whole glyph records by codepoint; nothing is re-rendered)</summary>

```python
import sys

def varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1
        r |= (c & 0x7F) << s; s += 7
        if c < 0x80:
            return r, i

def enc_varint(n):
    out = bytearray()
    while True:
        c = n & 0x7F; n >>= 7
        if n: out.append(c | 0x80)
        else:
            out.append(c); return bytes(out)

def fields(b):  # glyphs{1:fontstack*}, fontstack{1:name 2:range 3:glyph*}, glyph{1:id ...}
    i = 0
    while i < len(b):
        start = i
        key, i = varint(b, i)
        f, wt = key >> 3, key & 7
        payload = None
        if wt == 0: _, i = varint(b, i)
        elif wt == 2:
            n, i = varint(b, i); payload = b[i:i + n]; i += n
        elif wt == 5: i += 4
        elif wt == 1: i += 8
        else: raise ValueError(wt)
        yield f, wt, payload, b[start:i]

def glyph_id(g):
    for f, wt, _, raw in fields(g):
        if f == 1 and wt == 0:
            return varint(raw, varint(raw, 0)[1])[0]

src, dst, spec = sys.argv[1:4]
keep = [(int(a, 16), int(z or a, 16)) for a, _, z in (p.partition('-') for p in spec.split(','))]
out = bytearray()
for f, wt, payload, raw in fields(open(src, 'rb').read()):
    if f != 1 or wt != 2:
        out += raw; continue
    stack = bytearray()
    for gf, gwt, gp, graw in fields(payload):
        if gf != 3 or any(a <= glyph_id(gp) <= z for a, z in keep):
            stack += graw
    out += enc_varint(10) + enc_varint(len(stack)) + stack
open(dst, 'wb').write(out)
```
</details>

## Things the 9 Dec map must know

- **Italic is not shipped.** The 5.7.2 style asks for `Noto Sans Italic` (water labels), `Noto Sans Regular` and `Noto Sans Medium`. The `Noto Sans Italic/` folder holds Regular's glyphs, so the unmodified style never gets a 404. It is a byte-for-byte copy fetched under its own URL, about 76 KB raw per visit that shows water. **Decided 4 Dec:** the 9 Dec style maps `text-font` "Noto Sans Italic" to "Noto Sans Regular" (`contracts/components.md` 7.8), so the copy is never downloaded. The folder stays here only as a safety net.
- **`⇔` (U+21D4) is not in Noto Sans.** It appears only in ferry route names (P5, P6), which draw without the arrow (accepted 4 Dec). From z6 up, no other label character is above U+017F except the dashes, quotes and Roman numerals kept above. The one exception is U+200B, a zero-width space in "Nad Buďánkami Ⅱ" that draws as nothing anyway. This was checked with a full `tippecanoe-decode -Z 6` over the fields the style reads (`name`, `name:en`, `name2`, `name3`, `pgf:name*`, `ref`, `shield_text`). The only other hits are in `pgf:name:hi/mr/ne`, pre-shaped Devanagari that the style reads only for `lang` hi, mr or ne, never for `en`. Below z6 the archive holds world country and ocean labels in Cyrillic, Arabic and Tifinagh. A map zoomed out that far would request glyph ranges that are not shipped (404).
- **Every Czech letter of the GTFS stop names is present** in all three folders (Á Č Ď É Ě Í Ň Ó Ř Š Ť Ú Ů Ý Ž and lower case, plus ö ü ł ń ś ż).
- **Font budget, split (decided 4 Dec).** UI fonts (woff2) stay ≤ 90 KB, with 65.6 KB used (`docs/design/DESIGN.md`). Map label glyphs have their own budget of ≤ 250 KB gzipped and load lazily after first paint, so labels may pop in (`contracts/components.md`, "Phone performance budget" and 7.8). Measured: one visit that walks z8-15 requests 7 glyph files, 361.5 KB raw, 197.2 KB gzip -9. One phone first view (390x844 at DPR 2) requests 221-352 KB raw. Whether Render's CDN compresses `.pbf` is unknown, so the raw size may be what goes over the wire.
- **First view by mode (decided 4 Dec).** The phone first view opens at zoom 13 on the demo area. The whole-city zoom 11 view is for `desktop` and `/pitch` only, where 456 KB of tiles is fine. Measured first-view tiles at phone size (390x844, DPR 2; tiles are gzip MVT, so these are wire bytes): Palmovka z15 61 KB, Václavské náměstí z15 141 KB, Malostranská z15 75 KB, all Prague z11 456 KB. The phone z13 view is not measured yet; the 9 Dec acceptance in 7.8 checks it against 400 KB.

## Deploy

These files sit in `placeholder/`, the folder `fairylines-web` publishes before 9 Dec. Plain git, no LFS, every file under 100 MB (the `samples/` rule of `contracts/README.md`). `fairylines-web` deploys through the Dashboard or its deploy hook. A merge alone changes nothing on the site. After a deploy the files are served at `/prague.pmtiles`, `/fonts/...` and `/sprites/v4/...`.

### Render header rules

These are static-site header rules (Dashboard, and on 9 Dec `render.yaml`, component 7.11). Without them Render serves `.pbf` as `binary/octet-stream`, which the CDN does not compress, and sends `public, max-age=0, s-maxage=300` on every file [MEASURED 4 Dec 2026, after the first deploy].

| Path | Header | Value | Why |
|---|---|---|---|
| `/fonts/*` | `Content-Type` | `application/x-protobuf` | so the CDN can compress the glyphs (`binary/octet-stream` arrived at full size, 76,044 B for `Noto Sans Regular/0-255.pbf`) |
| `/fonts/*` | `Cache-Control` | `public, max-age=86400` | `contracts/cache-headers.md` |
| `/sprites/*` | `Cache-Control` | `public, max-age=86400` | `contracts/cache-headers.md` |
| `/prague.pmtiles` | `Cache-Control` | `public, max-age=86400` | `contracts/cache-headers.md`. No Content-Type change and no compression: the tiles are gzip inside the archive, and range reads need the bytes as stored |

Header rules take effect on the next deploy.

Result with the rules live [MEASURED 4 Dec 2026]:
- `/prague.pmtiles` answers 206 with `public, max-age=86400`.
- Glyphs arrive as `application/x-protobuf` with `content-encoding: br`.
- The 7 glyph files of a z8-15 visit cost 195.3 KB on the wire (361.5 KB raw). Without the two Italic files, which the 9 Dec style never requests, that is 122.7 KB. Both are inside the ≤ 250 KB gz map-label budget.

Checks after deploy:

```bash
curl -s -o /dev/null -D - -r 0-99 https://fairylines.app/prague.pmtiles
# expect: HTTP/2 206, content-range: bytes 0-99/26046995, cache-control: public, max-age=86400
curl -s -o /dev/null -D - -H "Accept-Encoding: gzip, br" "https://fairylines.app/fonts/Noto%20Sans%20Regular/0-255.pbf"
# expect: content-type: application/x-protobuf, content-encoding: br (or gzip), cache-control: public, max-age=86400
```

On 9 Dec the static site publishes `web/dist` instead, so the files move to `web/public/` (Vite copies it to `dist/` unchanged). The paths stay the same, so the same four rules go into `render.yaml`.

## Open it on pmtiles.io

1. Go to https://pmtiles.io.
2. Drag `placeholder/prague.pmtiles` from your checkout onto the page. This always works, because nothing leaves your machine.
   - The remote form is `https://pmtiles.io/#url=https%3A%2F%2Ffairylines.app%2Fprague.pmtiles`. It only loads if fairylines.app sends `Access-Control-Allow-Origin` for that file. On 4 Dec 2026 the site sent no CORS header (checked with `Origin: https://pmtiles.io`).
   - Decided 4 Dec: no CORS header is added, because the app is same-origin and doesn't need one. Use the drag-and-drop route.
3. The map view shows the tiles. The header and metadata panels show bounds 14.21,49.93,14.72,50.19, maxzoom 15, and seven layers: boundaries, earth, landcover, landuse, places, roads, water.
