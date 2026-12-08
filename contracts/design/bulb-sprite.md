<!-- tier: CORE. STRETCH parts are marked in the text: the WATCH mark (S0d), the tram tail (S10). Buses are never drawn. -->
# Bulb marks: stops, vehicles, pins

Tier: CORE, with the STRETCH parts marked below.

Tier of `maplibre-presets.json` (stated here, because a `tier` member would change that file's shape): CORE. `tramFlag` is CORE (row 5). `pitchOverrides`, `pitchJamTramHaloDim` and the corridor-tram row (`vehicleFocus`) are DECK ONLY.

Sources: `docs/SPEC.md` section 6c (layers 1, 2, 3 and 5), the token files in this folder, and `docs/design/DESIGN.md` (rules and reasons; it holds the text of the old spec section 6d). This file describes the marks in words. It holds no drawing code. The values live in `maplibre-presets.json` and `tokens.css`; if a number here differs from them, they win.

## What the "sprite" is

`docs/SPEC.md` names this file and describes no image. Every CORE mark is a circle or a line, drawn as a map layer from a preset; a halo is a blurred circle under its bulb. No image is needed for them. A circle's ring is always solid (a circle stroke cannot be dashed).

Sizes below are radii in px at zoom 13, as the presets give them; they scale to 0.42 of that at zoom 10 and 2.1 times at zoom 16. A ring is a stroke width in px. Pitch sizes are the `pitchOverrides` of the preset file, also radii, in 1920-frame pixels. Every "Pitch" column below: DECK ONLY (Meet, 360p): not built in the app; the deck copies these values.

## Rules for every mark

- The look is `docs/design/DESIGN.md`, "Fairy-light rules": a thin wire, gold stop bulbs with a halo, dim fillers, white tram sparks. No gradient, no shadow.
- Every stop bulb is a real tram stop. Only fillers are decoration.
- State is a shape or a motion, never colour alone.
- A block switches light off: a dark core with a ruby ring, ruby dashes. A jam turns red and pulses slowly.
- The only gold on the map is the stop bulb. Only trams are white.
- The map draws trams only. Buses are not drawn. The model never moves or draws a vehicle.
- One selection at a time.

## Cable (layer 1)

| Mark | Preset | Look | Phone and desktop | Pitch (DECK ONLY) | Tier |
|---|---|---|---|---|---|
| Tram wire | `stringWire` | thin solid line in `--string-wire`; no mode colour, no glow line | width 1 | 9 in `--cable` at opacity .45; not drawn by the deck (the B7 lights have no wire); the deck's phone uses the app value | CORE |
| Jam stretch | `jamGlow`, `jamWire` | the wire between two stop bulbs in `--jam-out` under a blurred red glow in `--jam` that pulses slowly (`--jam-pulse`) | wire 1.4, glow 16 | not drawn | CORE |
| Dead cable | `cableSeveredUnder`, `cableSevered` | ruby dashes (`--jam`) on a dark under-line (`--night`); dashes mean dead cable and nothing else | width 3 on 6 | 9, no under-line | CORE |
| Snowdrift | `snowdrift` | one solid ice-blue line (`--forecast`), never dashed; three widths by `plus_min` | 8, 6, 4, soft edge | 18, 14, 10, hard edge | CORE |
| Modelled queue behind a block | `queue` | one solid ice-blue line (`--forecast`) | width 6, soft edge | 14, hard edge | CORE |
| Metro | `metroLine`, `metroStop` | faint line in `--cable` and station dots in the line colour, both at opacity .45 | width 1.2, dots 2 | not drawn | not in CORE (no transit layer in the basemap; owner, 7 Dec) |

Bus cable is not drawn. The Snowdrift carries the printed labels `+10`, `+20`, `+30` and always sits under a MODELLED chip.

## Stop bulbs (layer 2)

| Mark | Preset | Look | Phone and desktop | Pitch (DECK ONLY) | Tier |
|---|---|---|---|---|---|
| Stop bulb | `stopBulb`, `stopHalo` | gold disc in `--stop-bulb` on a blurred halo in `--string-glow`; one per real tram stop, shown from the zoom of `stopMinZoom` | 2.9, halo 9 | 11, halo 64, on the corridor in the jam beats only | CORE |
| Filler | `fillerBulb` | small dim disc in `--string-glow` at opacity .8, no halo, about 9 px apart between stops; also a stop hidden at low zoom | 1.3 | not drawn | CORE |
| Jam bulb | `jamBulb`, `jamHalo` | the stop bulbs and fillers of a jammed stretch in `--jam`, pulsing with the stretch; 1 in 4 fillers burnt out in `--jam-out`, steady, with no halo | filler 2.4, halo 8; stop 3.77, halo 10.8 | not drawn | CORE |
| Dead bulb | `deadBulb` | dark core in `--night`, ruby ring (`--jam`); every bulb of a closed stop (a stop-area closure). In the deck (DECK ONLY) it is the stall point, with a core in `--dead` and one wide red halo (`deadBulbHalo`, 128) | 4.35, ring 1.8 | 15, ring 9 | CORE |
| Selection ring | `selectRing` | empty circle with a ring in `--text` around the selected mark | 13, ring 2 | 45, ring 9 | CORE |

Halo opacity is capped at low zoom: half at zoom 10, full at zoom 13. The jam pulse: the glow, the red wire and the lit jam bulbs move between 0.6 and 1.0 opacity on a 1,200 ms sine (`--jam-pulse`, about 0.8 Hz); burnt-out fillers and stuck trams stay steady. Under `prefers-reduced-motion` the jam is steady red. No pulse in the deck.

## Vehicle marks (layer 3)

Four looks, one per vehicle state of `docs/SPEC.md` section 4 (MOVING, STANDING, STALLED, NO_SIGNAL), told apart by shape and never by colour alone. The flag marker is a fifth mark, not a fifth state.

STANDING is a drawing rule on the client, not a field the server sends. It is drawn on the live map only; replay does not draw it. It is judged between two consecutive fresh fixes of one vehicle only, and only for a vehicle that is not in a jam. Gap of 150 s or less: moved under 15 m = STANDING, 15 m or more = MOVING. Gap longer than 150 s: the vehicle keeps its previous state. (150 s and 15 m are design choices.) The client knows a fresh fix by a newer `fix_ts` in the live file; in replay no STANDING is judged (`contracts/openapi.yaml`, "Vehicle states"). STALLED is a tram in `members[]` of an open jam, or in `observed[].vehicles` of an opened past jam. NO_SIGNAL is `no_signal[]` of `/api/incidents/live` when live; in replay it is not drawn (`contracts/chunks.md`).

| State | Preset | Look | Phone and desktop | Pitch (DECK ONLY) | Tier |
|---|---|---|---|---|---|
| MOVING (the default) | `tram`, `tramHalo` | white-hot spark in `--tram-bulb` on a halo in `--tram-glow`. STRETCH (S10): two fading tail ghosts 4.5 px apart (0.75 and 0.5 of its size) | 3 at every zoom up to 13 (6 px across), 3.99 at 16 for the brightest; halo 6.5 from zoom 10 to 13, 13.65 at 16 | 5 in `--bulb`, halo 36 in `--string-glow`, no tail | CORE; the tail is STRETCH (S10) |
| STANDING (standing or dwelling, not in a jam) | `vehicleStanding` | the same point with a thin ring in `--bulb-idle` | 1.2 to 4 by zoom, ring 1 | 6, ring 3 | CORE |
| STALLED (a tram in a detected jam) | `vehicleStalled`, `vehicleStalledHalo` | red bulb: core in `--jam-hot`, ring and halo in `--jam`, queued inside the red stretch | 3.4, ring 1.8, halo 15 | 6 in `--bulb`, halo 36; the head tram is the stall point above | CORE |
| NO_SIGNAL (no fresh fix for 300 s) | `vehicleNoSignal` | hollow point at the last position: ink core, thin grey ring in `--map-label` | 1.6 to 4 by zoom, ring 1 | 6, ring 3 | CORE (trams; buses are never drawn, S5 only counts them) |
| Corridor tram in the deck | `vehicleFocus` | DECK ONLY (Meet, 360p): not built in the app; the deck's phone does not use it (it draws trams with the app's `tram` and `tramHalo`). Warm point, larger than the rest | 4 | 6 | DECK ONLY |
| Flag marker | `tramFlag` | one small marker on a lone tram flagged after 600 s (10 min): dark core in `--dead`, ring in `--ice` | 3, ring 1.5 | 9, ring 3 | CORE (row 5) |

- A moving tram's spark is never drawn smaller than 6 px across on screen, at any zoom and any brightness (owner, 5 Dec 2026 evening): the `tram` preset's radius is 3 from zoom 10 to 13 and 3.99 / 3 / 3 at zoom 16; the brightness classes differ by opacity only. Its halo (`tramHalo`) is never smaller than about twice the spark: radius 6.5 from zoom 10 to 13 and 13.65 at zoom 16.
- The bus flag: a bus or trolleybus that is in service and has stood within 50 m for 7,200 s (2 h) or more [UNMEASURED threshold]. It is listed in `bus_stalled[]` of `/api/incidents/live` and is not drawn: the map draws trams only (owner, 5 Dec 2026). It is a flag on a bus, not a fifth state. It never opens a jam and never reaches Better Stack.
- The lone-tram flag (`lone_flag` in `contracts/detector.yaml`, listed in `tram_flags[]`) is drawn as the one small marker above, with the preset `tramFlag` (named `busFlag` until 5 Dec 2026). Live only. It is not a jam.
- The marker uses only existing values: the preset `tramFlag`, with `--dead` and `--ice`. No new token.
- WATCH has no mark in CORE: `watch[]` is always empty. The WATCH mark is STRETCH (S0d). Its look: `docs/STRETCH.md`, S0d.
- A tram slides one update behind and is never drawn ahead of its last fix (no extrapolation), on the phone too.
- The tail is STRETCH (S10). When built it is drawn at every zoom, and it is the first thing dropped if fps falls. Never a tail in the deck.
- Replay chunks carry no bearing (`contracts/chunks.md`), so in replay a tail (S10) takes its direction from the tram's own movement.
- DECK ONLY (Meet, 360p): not built in the app; the deck copies these values. In the corridor frames every tram outside the corridor drops to 25 % opacity (`dimOpacity`). The deck's phone does not use it.
- Observed stalled trams are REAL and are drawn as their own red bulbs on top of the modelled ice-blue line.

## Market pin (layer 5)

| Mark | Preset | Look | Phone and desktop | Pitch (DECK ONLY) | Tier |
|---|---|---|---|---|---|
| Market pin | `lantern` | plain disc in `--bulb-idle`; name label from zoom 13.5 | 7 | not drawn (opacity 0) | CORE |

Decoration only. One pin per market in `contracts/markets.geojson` (`id, name, lat, lon`). Never selected, never gold, no tap action, no data behind it.

## Not in this file

- The advent door bulbs. They are page elements in the sheet, not map marks (see `phone-sketches.md`).
- Any image file. If a mark ever needs one, it is added here first.
