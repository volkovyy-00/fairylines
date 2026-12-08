---
name: Fairy Lines
description: Prague trams as strings of fairy lights. A thin wire, gold stop bulbs, white tram sparks on a near-black city.
colors:
  ink: "#07090F"
  midnight: "#0D1526"
  surface: "#131C30"
  line-faint: "#1E2840"
  cable: "#2A3350"
  text: "#FFF4DC"
  text-muted: "#9AA6BF"
  map-label: "#7A8499"
  bulb: "#FFE8B0"
  bulb-idle: "#6E6654"
  gold: "#F5C542"
  ruby: "#FF4D6A"
  dead: "#2A2F3A"
  emerald: "#3DDC97"
  lavender: "#C9B8FF"
  ice: "#8FD3FF"
  amber: "#FFB547"
  night: "#030408"
  string-wire: "#5A4520"
  string-glow: "#FFB03A"
  stop-bulb: "#FFC95E"
  tram-bulb: "#FFFFFF"
  jam: "#FF2740"
  metro-a: "#3DDC97"
  metro-b: "#E6E04A"
  metro-c: "#FF7A59"
typography:
  hero-number:
    fontFamily: "Sofia Sans Semi Condensed, system-ui, sans-serif"
    fontSize: "84px"
    fontWeight: 800
    lineHeight: 0.85
  headline:
    fontFamily: "Sofia Sans Semi Condensed, system-ui, sans-serif"
    fontSize: "32px"
    fontWeight: 700
    lineHeight: 1.05
  title:
    fontFamily: "Sofia Sans Semi Condensed, system-ui, sans-serif"
    fontSize: "20px"
    fontWeight: 600
    lineHeight: 1.2
  body:
    fontFamily: "Sofia Sans Semi Condensed, system-ui, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.35
  label:
    fontFamily: "Sofia Sans Semi Condensed, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 700
    letterSpacing: "0.08em"
rounded:
  sm: "6px"
  md: "12px"
  lg: "20px"
  sheet: "24px"
spacing:
  s-1: "4px"
  s-2: "8px"
  s-3: "12px"
  s-4: "16px"
  s-6: "24px"
  s-8: "32px"
  tap: "56px"
components:
  button-primary:
    backgroundColor: "{colors.bulb}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    height: "56px"
  chip-modelled:
    textColor: "{colors.lavender}"
    rounded: "{rounded.sm}"
    padding: "6px 12px"
  line-badge:
    backgroundColor: "{colors.bulb}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    height: "26px"
  sheet:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.sheet}"
---

# Design System: Fairy Lines

Status: **proposed direction, not yet built.** No application code exists. Token values are normative in `contracts/design/` (`tokens.css`, `tokens.ts`, `maplibre-presets.json`); this file holds the rules and the reasons. The two together are the only home of design tokens: the old spec section 6d is deleted, and its text now lives under "Token rules and reasons" below. Any render made so far is a throwaway proof outside the repo, with a synthetic network and synthetic numbers. `IMPECCABLE-CRITIQUE.md` is a dated review record (1 Dec 2026); where it differs from this file, this file wins. Colour, type, buttons and chips are CORE. The layouts and signature components below are tagged CORE or STRETCH, as in `docs/SPEC.md` section 7: STRETCH is built only if the 14:45 checkpoint is green, and no CORE element depends on a STRETCH one.

## Overview

**Creative North Star: "One string of lights in a dark room."**

A string of fairy lights is a thin wire you barely see and a row of small warm bulbs you cannot stop looking at. That is the whole system. Every tram line is a wire with gold bulbs at its real stops and small dim bulbs between them; every tram is a white spark sliding along it. The city under it is near-black, so the lights carry the image. When a line jams, that stretch of the string turns red and pulses slowly, like a set gone wrong. The queue the model expects behind it, the Snowdrift, frosts the string in ice blue.

The surface is dark because the product is light. It is opened in a dim venue, on a phone, by someone who gives it one glance. So each screen has one answer in large gold type: on the app first screen, the number of trams queued in the worst open jam (`n_queued`, behind the head; `contracts/components.md` 7.9, derived values), or `{trams_now}` ("trams live") when there is no jam; after a block, the number of trams the model holds.

This is deliberately not a navigation app. No coloured line spaghetti, no destination pins, no floating pill buttons over a map. The map shows trams only.

**Key Characteristics:**
- Thin wire, warm bulbs, white trams. The look has one home: "Fairy-light rules" below.
- Every gold bulb is a real tram stop. The small fillers between stops are there only to make the line read as a string.
- One hero number per screen, in gold. One selection per screen, a text-colour ring.
- A jam is red and pulses slowly; the forecast is ice blue; a block is ruby dashes. Each differs by shape or motion as well as colour.
- Observed and modelled are drawn apart: stuck trams are red bulbs, the modelled queue is the ice-blue line under a MODELLED chip.
- Every slider and track carries a short visible label saying what it does.

## Colors

A near-black ground, warm light on the map, and one gold that the sheet spends on a single number.

### Primary
- **Bulb** (#FFE8B0): the primary button, tram line badges and lit door bulbs.
- **Gold** (#F5C542): the hero number. Nothing else in the sheet.
- **The map lights:** String Wire (#5A4520), String Glow (#FFB03A: fillers and halos), Stop Bulb (#FFC95E, gold) and Tram Bulb (#FFFFFF, with a #FFF6DC halo). Only trams are white.

### Secondary
- **Jam** (#FF2740): a jammed stretch, its stuck trams, a dead cable's dashes and a dead bulb's ring. Jam text on the sheet is #FF6B7D (5.6:1 on surface).
- **Ruby** (#FF4D6A): the outline of a jam mark on the rewinder track, and failure status.
- **Ice** (#8FD3FF): the forecast. The Snowdrift line, the modelled queue behind a block, and their labels. Also bus badges and the ring of the one flag marker (CORE).
- **Amber** (#FFB547): degraded-status text only. It is never on the map: it vanished against the warm strings.
- **Lavender** (#C9B8FF): "this number is modelled", and "this is a replay". The MODELLED chip outline and the REPLAY badge. Never decoration.
- **Emerald** (#3DDC97): "this is live". The LIVE stamp and today's advent bulb.

### Neutral
- **Night** (#030408): the map ground. The basemap is dimmed to it; only water (#0A1120), major roads and rail (#0A0D16) and labels (#4E586E) differ.
- **Ink** (#07090F): the ground of the sheet, the pitch frame and label plates.
- **Surface** (#131C30) and **Line Faint** (#1E2840): the sheet and its dividers. Line Faint also draws slider tracks and the hatching of a recording gap.
- **Cable** (#2A3350): the faint metro line, and the tram cables of the deck (DECK ONLY).
- **Dead** (#2A2F3A): the dark core of a jam mark on the rewinder track.
- **Bulb Idle** (#6E6654): unlit glass. An unlit door, the sheet handle, the ring of a standing vehicle, a market pin.
- **Text** (#FFF4DC, 18.2:1) and **Text Muted** (#9AA6BF, 8.1:1; 6.9:1 on surface). Text is also the colour of the selection ring.

### Named Rules
**The Gold Rule.** `--gold` is the hero number: one per screen, and nothing else uses it. Pins, chips, doors, labels, progress bars and metro B are never gold (metro B is lemon, #E6E04A). The stop bulbs have their own gold (`--stop-bulb`) and are the only gold on the map.

**The Lights Out Rule.** A block switches light off. Every bulb of a blocked stop is a dark core with a ruby ring, and a blocked stretch is ruby dashes on dark; dashes mean dead cable and nothing else. A jam is not switched off: it turns red and pulses slowly. Colour never carries the state alone.

**The Snowdrift Rule.** The Snowdrift is one solid ice-blue line (`--forecast`). Its three steps differ by line width and by the printed labels `+10`, `+20`, `+30`, never by dash density or hue. Ice blue on a tram line means a modelled queue only, and it always sits under a MODELLED chip.

**The Ring Rule.** Selection is a text-colour ring: the selected jam, door or preset. One selection at a time.

The deck palette (#0E1428 stage, gold #F4C46A, red #FF4D4F) may differ from the app tokens; inside the deck's phone the app tokens apply exactly. The Gold Rule holds inside the phone: a cleared jam is drawn as a normal wire there, and only the deck's stage dot turns gold.

## Typography

**The one font:** Sofia Sans Semi Condensed (with system-ui, sans-serif), for text and numbers alike.

**Character:** Sofia Sans was commissioned as the city typeface of Sofia [UNVERIFIED, from memory], and its semi-condensed width fits "Jiřího z Poděbrad" in a 390 px row without shrinking the type. It is SIL OFL 1.1, covers Latin Extended-A, and weighs 60.2 KB as two variable woff2 files (measured 1 Dec 2026; listed under "Token rules and reasons").

### Hierarchy
- **Hero number** (800, 84 px phone / 300 px deck, line-height 0.85, tabular figures): the single number a screen is about. Always gold. In the deck (DECK ONLY) a value of 4 or 5 characters is set at 200 px.
- **Headline** (700, 32 px, 1.05): the jam that number belongs to (its two stop names), or the status sentence.
- **Title** (600, 20 px, 1.2): names in secondary rows.
- **Body** (400, 17 px, 1.35): the lines hit, the minutes blocked, the Snowdrift cells. Body text is never below 17 px on the phone; map labels use the Label style (owner, 5 Dec 2026).
- **Label** (700, 14 px, 0.08em, uppercase): LIVE, REPLAY, MODELLED, REPLAYED DETECTION and DRY RUN, the short labels of sliders and tracks, and the labels on the map (the Snowdrift `+10`, `+20`, `+30`).

## Layout

Phone (CORE): a full-bleed map with a bottom sheet in three heights (peek 132 px; half 48dvh in the app, 60dvh only once a block is set or in REPLAY; full 88dvh), cycled by tapping or swiping the 56 px sheet header. The sheet is never taller than the space under the status line: on a short screen it shrinks, its content scrolls, and the pinned button never covers the last row. Peek holds the status line: with open jams "{n_open} tram jams right now" ("1 tram jam right now" for one) and then the worst open jam; with none "No tram jam right now". Half holds, with open jams, the same count line and then the hero (headline left, hero number right), the row "Jams here since {first_day}" (one dot per recorded jam of this stop area on the 6 px bar of the rewinder; day labels under the first, the selected and the last dot; the sub-line "jammed {n}× since {first_day}"; tapping a dot behaves like tapping a jam mark on the rewinder track; source: `history/index` marks by `area_name`; hidden when the jam is the only jam recorded with that `area_name`), the Snowdrift row, the incident card, and a "Block the track here" row pinned to its bottom edge (in replay the pinned button is "Back to live" instead). Full adds the closure slider, the door bulbs with the two rewinder tracks, the counters and About. Nothing floats over the map except one line of status text (the LIVE or REPLAY badge); the three Snowdrift labels are anchored to the map, not to the screen. Rows are single 56 px lines separated by hairlines, not cards. Spacing is a 4 px scale.

Rewinder (CORE): the ten door bulbs pick the day, and two tracks sit under them. The first track covers the whole recording since `{first_ts}`, in 5-minute bins, drawn from `GET /api/history/index`. The second track is one day wide, in 5-minute steps; each step loads one 5-minute chunk. Each track is one 56 px row with a 6 px bar and a 24 px thumb. On both, a jam is a dark block with a ruby outline, at least 6 px wide, and a recording gap is hatched, so a gap is drawn as a gap. Play and pause run at 1x, 10x and 60x. The closure slider uses the same bar and thumb. Every slider and track carries a short visible label saying what it does ("Day", "Time of day", "Playback speed", "How long the track stays blocked", "Time since the block began"); an unlabelled control is banned. In REPLAY the Half sheet (60dvh) holds, in this order: the hero, "Jams here since", the one-day "Time of day" track and Play, and the card; its content scrolls at 60dvh. The whole-recording track and the doors stay in Full. The thumb stays on 5-min steps and the map redraws when the thumb lands. STRETCH (S1): hourly keyframes, 600x and a smooth drag preview.

Desktop: in CORE a wide window shows the phone layout, and the map is framed to fit the tram network (`fitBounds`, with padding for the sheet), not set to a fixed zoom. Zoom 11 is a phone and budget rule only. The same sheet as a fixed right column is STRETCH (S0f). Rails, extra panels and the network lamp are STRETCH (S9).

No WebGL2: in CORE the page shows one line and nothing else: "This browser cannot draw the map. Open the link in Chrome or Safari." The list-only sheet (open jams, Snowdrift numbers, the closure result and the doors as text) is STRETCH (S0e).

Pitch (1920×1080). DECK ONLY (Meet, 360p): not built in the app; the deck copies these values. The phone stands at the right (`contracts/pitch.md` section 4 gives its placement); titles, one number and one sentence take the left column; for the incident beat the drawn card sits left of the phone. Every size is chosen at one third scale, because a 360p viewer sees 640×360: text 54 px (18 px received), lines 9 px (3 px, hard floor 6 px), the number 300 px (100 px), the bar 18 px (6 px) with a 54 px thumb. B1 is four photo panels and B2 one photo; the only map on stage is the B7 lights, drawn with the pitch presets: 90 real stop positions as warm points with one soft, wide halo (`--pitch-halo-r`, `--pitch-stop-halo-r`), no wire and no tail. Inside the phone the app's own map and sizes apply. Caption labels may fade in at most 300 ms; every other move is 600 ms or more (`--d-min`). One thing moves at a time, scenes change by hard cut, the clock badge shows no seconds, and the QR frame (70vh, held 12 s or more) is fully static. The beats and the spoken words have one copy, `contracts/pitch.md` section 2, and the Meet-safe sizes section 4; this paragraph only gives the reasons.

## Elevation & Depth

No shadows. Depth is tonal: night map, surface sheet, one hairline between them. Nothing in the sheet is blurred. On the map only light is blurred: the halo of a bulb, the red glow of a jammed stretch, the soft edge of the forecast line. The deck keeps one wide halo per light and nothing else (DECK ONLY; `contracts/pitch.md`, section 4).

## Shapes

Circles are light: bulbs, trams, pins. Rings are state: a ruby ring on a dark core is a dead bulb, a text-colour ring is the selection, an unlit-glass ring is a standing vehicle, a grey ring around an empty core is no signal, an ice ring is a flag (CORE). Lines are cable: a thin warm wire is a tram line, ruby dashes are dead cable, solid ice blue is the Snowdrift. Rectangles are information: the sheet (24 px top corners), buttons (12 px), badges and chips (6 px). There are no pills in the app (the deck's stage "flat pill", `--r-pill` on `--ink`, is DECK ONLY: `contracts/pitch.md` section 4), no nested cards, and no drawn icons where a circle will do; a market is a plain disc, not a tree glyph in a ring.

## Fairy-light rules

The owner approved this look on 4 Dec 2026 from clickable mockups (`docs/design/mockups-v4-notes.md`). Values live in `contracts/design/tokens.css` and `maplibre-presets.json`. Sizes are radii at zoom 13; they scale to 0.42 of that at zoom 10 and 2.1 times at zoom 16.

1. **The string.** A tram line is a thin wire (`--string-wire`) with a soft warm bloom. The bloom is the halos of its bulbs, never a glowing line: route shapes overlap on shared track, and a glowing line would stack into a blob.
2. **Three tiers of light.**
   - *Stop bulb:* gold (`--stop-bulb`), 2.9 px, halo 9 px. The biggest fixed light.
   - *Filler:* a small dim bulb between stops, 1.3 px, opacity .8, no halo, about 9 px apart. It marks nothing; it makes the line read as a light string.
   - *Tram:* a white-hot spark, radius 3 px (never under 6 px across), halo radius 6.5 px from zoom 10 to 13 and 13.65 px at zoom 16 (never smaller than about twice the spark). Brighter than a stop bulb; smaller than one from zoom 14 up (below that the 6 px floor keeps it the same size or larger). STRETCH (S10): two fading tail ghosts 4.5 px apart.
3. **Bulbs are real stops.** A stop is all tram platforms that share one `stop_name` in PID GTFS `stops.txt` (284 names). A stop whose platforms are more than 110 m apart gets one bulb per street (313 bulbs).
4. **Low zoom.** Halo brightness is capped: half at zoom 10, full at zoom 13 (`--glow-cap-far`). Stops with 5 or more lines always show (47 bulbs), 4 lines from zoom 11.5, 3 lines from 12.1, the rest from 12.6. A hidden stop is drawn as a filler.
5. **Jam.** The stretch between two stop bulbs turns red (`--jam`): its stop bulbs and fillers are red, and 1 in 4 fillers is burnt out (`--jam-out`). The jam glow and the red stretch pulse slowly between 0.6 and 1.0 opacity on a 1,200 ms sine (`--jam-pulse`, about 0.8 Hz). The burnt-out fillers and the stuck trams stay steady. The stuck trams are red bulbs (3.4 px, halo 15 px) queued inside the stretch, the brightest things on the map. A stepped flicker is banned: every 140 ms is about 7 flashes a second, above the WCAG 2.3.1 limit of fewer than 3 (owner, 5 Dec 2026).
6. **Forecast.** The Snowdrift (MODELLED) is ice blue (`--forecast`), not amber: amber vanished against the warm strings.
7. **Block the track here.** Tapping a stop bulb blocks the whole stop: every bulb of the stop is dead (dark core, ruby ring) and the cables to the next stops are ruby dashes. Tapping the wire between two stops blocks one direction of one stretch: one dashed cable, no dead bulb. Tap order on the map: (1) a stop bulb within 20 px blocks that stop (unchanged); (2) otherwise a stuck tram or a jammed stretch within 20 px selects that jam: ring, 700 ms `fitBounds` to the stretch, sheet to Half on that jam; (3) otherwise bare wire within 10 px blocks that cable. The jam row and "Show on map" do the same as (2). Fallback if cut at 14:45: only the jam row selects. Acceptance: tapping a jammed stretch selects the jam and does not open the block sheet; tapping the stop bulb at its end still does. The modelled queue is one ice-blue line. Once the block has ended (the slider minute is past the block length) the title reads "{name}: back on", a line says "Queue gone by +{N} min", and the button reads "Back to live map" instead of "Switch it back on".
8. **Trams only.** Metro is not drawn in CORE (no transit layer in the basemap; owner, 7 Dec). Buses are not drawn.
9. **Basemap and snow.** The basemap is dimmed to near-black (`--night`). Light snowfall over the map is optional.
10. **Motion.** A tram slides one update behind and is never drawn ahead of its last fix (no extrapolation). Each slide lasts until the next update: the poll interval live (`pollMs`, 10 s), and in replay one chunk step (10 s of recording) divided by the playback speed. Every tram slides; there is no cap. Under `prefers-reduced-motion` the jam is steady red and the snow is off. If fps drops, the jam pulse goes first (steady red), then the tails.
11. **Measured.** Laptop (Intel Iris Plus 645): 60 fps at 384 trams. The owner's iPhone: 50 fps at 380 trams with tails at replay 10x (41 to 45 fps before the tails were added). The bar is 30 fps.

## Components

### Buttons
- **Shape:** 56 px high, 12 px radius, full width in the sheet.
- **Primary:** bulb fill, ink text, 700. One per screen ("Switch it back on"; "Back to live map" once the block has ended).
- **Secondary:** text-only in `text`, 56 px target, no outline box ("Back to live", "Show on map").

### Chips
- **MODELLED / LIVE / REPLAY / REPLAYED DETECTION / DRY RUN:** 14 px label type. MODELLED is a 1.5 px lavender outline with lavender text, no fill. LIVE is an 8 px emerald dot plus text, with no container at all. REPLAY and REPLAYED DETECTION are lavender text. The LIVE or REPLAY badge is on screen whenever vehicles are; the MODELLED chip is on screen whenever a modelled number or the forecast line is.

### Navigation
- **Choice rows** (block length 10 / 20 / 30 / 60 min; replay speed 1x / 10x / 60x): equal text targets in the sheet; the selected one is `text` with a 2 px bulb underline, the others muted.
- **Sheet handle:** 36×4 px bar, 56 px tap area.

### Map marks (signature, CORE)
The wire, the three tiers of light, the jam, the forecast and the block are the "Fairy-light rules" above. The marks below are not part of the approved mockups and keep their old shapes until the owner decides (`docs/design/mockups-v4-notes.md`).
- **Standing or dwelling:** the tram point with a 1 px unlit-glass ring. STANDING is a drawing rule on the client, on the live map only (replay does not draw it). It is judged between two consecutive fresh fixes of one vehicle only. With a gap of 150 s or less: moved under 15 m is STANDING, 15 m or more is MOVING. With a gap longer than 150 s the vehicle keeps its previous state. (150 s and 15 m are design choices.) The client knows a fresh fix by a newer `fix_ts` in the live file; in replay no STANDING is judged (`contracts/openapi.yaml`, "Vehicle states").
- **No signal** (no fresh fix for 300 s): an ink core with a 1 px grey ring, at the last position.
- **Bus flag** (CORE, row 5): listed, not drawn. A bus or trolleybus that is in service and has stood within 50 m for 2 h (7,200 s) or more is listed in `bus_stalled[]`; the map draws trams only, so it gets no marker (owner, 5 Dec 2026). The threshold is UNMEASURED. The flag never opens a jam and never reaches Better Stack.
- **Lone-tram flag** (CORE, row 5): one small marker, a 3 px dark core with a 1.5 px ice ring (9 px and 3 px in the deck, DECK ONLY; preset `tramFlag`, colours `--dead` and `--ice`), on a tram that is in service, is not head or member of an open jam, and has stood for 10 min (600 s). It is drawn live only, never in replay. The flag is not a jam and never reaches Better Stack.
- In replay a tram's tail (S10) takes its direction from the tram's own movement: replay chunks carry no bearing (`contracts/chunks.md`).
- **Selection ring:** a 2 px text-colour ring around the selected mark.
- **Market pin:** 7 px disc in bulb-idle. Decoration only: never selected, never gold.
- Buses are never drawn, also with no signal: S5 only counts them (owner, 5 Dec 2026). STRETCH: the **WATCH mark** (S0d). In CORE `watch[]` is always empty and nothing is drawn for WATCH. The look of a WATCH mark is an open point of `docs/STRETCH.md`, S0d.

The map draws only what the detector and the engine return; no number appears that they do not output. The red stretch and its stuck trams are observed. The ice-blue line is MODELLED and sits under the chip. Trams are recorded positions, so the model never moves or draws them.

### Incident card (CORE)
A few lines between two hairlines, not a box inside the sheet: an optional label (`REPLAY`, `REPLAYED DETECTION` or `DRY RUN`), a title, one plain sentence, and the link "Open in Better Stack" when a live incident exists and its `betterstack.url` is not null (`contracts/components.md` 7.9; hidden for a replay incident, which has no public page).

| State | Title | Sentence |
|---|---|---|
| Open | Alert sent | The sentence of its `official.outcome` (table below) |
| Cleared, incident not resolved (`t_clear` not null; `betterstack.resolved_at` null, or no incident) | Jam cleared | "Trams moved again at {t_clear}." |
| Resolved | Jam cleared | "Trams moved again at {t_clear}. Better Stack closed the incident." |
| Featured replay | Replayed jam · {event_date} | "Our detector would have fired at {t_detect}. No Better Stack incident existed then. This incident is a replay." (the exact honesty string of `contracts/placeholders.md` section 7, then one sentence; no outcome clause) |
| Replayed detection | No alert was sent | "Our detector would have fired at {t_detect}. No Better Stack incident existed then." (the exact honesty string of `contracts/placeholders.md` section 7) |
| Dry run | Nothing was sent | "This is a dry run. We would have alerted Better Stack at {t_detect}." |
| Failed | Alert not delivered | "We could not reach Better Stack. The jam is still tracked here." |
| Part of another jam | Part of a bigger jam | "This queue belongs to the {owner from_name} → {owner to_name} jam. One alert covers both." |
| Part of, owner dry run | Part of a bigger jam | "This queue belongs to the {owner from_name} → {owner to_name} jam. That alert was a dry run, so nothing was sent." |
| Part of, owner failed | Part of a bigger jam | "This queue belongs to the {owner from_name} → {owner to_name} jam. That alert could not be delivered." |

A cleared owner jam stays in the live list for 15 min after CLEARED; its card turns to 'Jam cleared / Trams moved again at {t_clear}.' at CLEARED, and the sentence ends with 'Better Stack closed the incident.' once `betterstack.resolved_at` is set. The deck's phone copies these strings exactly.

The Open sentence follows `official.outcome` of the per-jam file; a live jam has `official: null` (`contracts/schemas/incident.json`, JamFile) and takes the last row of the table below (the outcomes: `contracts/placeholders.md` section 6; owner, 5 Dec 2026). The Featured replay card has no outcome clause: no Better Stack incident existed on the day of the jam.

| `official.outcome` | Sentence |
|---|---|
| A (stop match; the feed was 1 min or more later) | "We alerted Better Stack at {t_detect}. The alert appeared in the city's open feed {lead_min} min later." |
| B (stop match; the feed had it first or within the minute) | "We alerted Better Stack at {t_detect}. The city's open feed already had it; we confirm it." |
| R, C, D, no match, or `official` null (every live jam) | "We alerted Better Stack at {t_detect}, {detect_latency} after the trams stopped." |

Times in a sentence are `HH:MM`. `{detect_latency}` is `t_detect` minus `t_start` of the per-jam file; it has no stored field of its own. In a sentence it reads "4 min 40 s" (under a minute "40 s", whole minutes "2 min"). `{lead_min}`, `{detect_latency}`, `{from_name}` and `{to_name}` are in the one placeholder list, `contracts/placeholders.md` section 2. `{owner from_name}` and `{owner to_name}` are the two stop names of the jam named by `part_of` (the owner), the pair also used in `docs/SPEC.md` 6f: from the owner's entry in `/api/incidents/live` while it is open, otherwise from `GET /api/incident/{part_of}`. The city-alert part of the sentence never appears in the deck (`contracts/placeholders.md` section 6). The recorder stores the city's alerts with the feed's own timestamps (`lake/alerts`). The exact strings that are posted to Better Stack (`contracts/betterstack.md` section 12) are unchanged. The app shows them, and every other technical line, only under a collapsed "Details" row: the id and status exactly as Better Stack returned them, the created and sent stamps, the open-feed line `{lead_outcome}` (one of five stored strings, `contracts/placeholders.md` section 6), the info line `FEED {alert_seen} · ALERT START {alert_start}` when an alert was matched, and the raw error of a failed call. A failure title is jam-red text. The card never shows an id that Better Stack did not return.

### Counters row (CORE, row 17)
One row in the Full state, above About. Every value is computed and none is typed by hand. It reads: snapshots, vehicle positions, days recorded since `{first_ts}`, then "{jams_total} jams detected", then "median lead {median_lead_min} min · {lead_n} of {jams_total} with an alert naming the stop". The median-lead part is hidden when `{lead_n}` is 0. `{lead_n}` counts only jams whose alert matched on a stop (outcome A or B); a related alert (outcome R) is not in the count or the median. `{median_lead_min}` can be negative (the open feed was first) and is printed with its sign. The values come from `/api/stats`. Numbers use Sofia Sans with tabular figures; nothing in this row is gold.

### On-screen strings that carry these numbers
The deck's strings and beats have one copy, `contracts/pitch.md` section 2.
- The app shows the measured `{detect_latency}`; the words are 'monitoring' and 'rapid reaction'.
- The stop-area headline reads "{area_trams} trams stuck near {area_name}". It is a headline only; nothing is detected, ranked or forecast from it. The map label at the stall point reads `NEAR {area_name}`: the name is a stop name of the owner jam and the tram may stand between stops.
- The deck shows and speaks no lead and nothing about the open feed, on any card. The reason has one copy, `contracts/placeholders.md` section 6.
- No event fact is typed by hand on any screen: no stop name, date, time, tram count, line or duration. Only placeholders, filled at run time from the batch pass. The start of the recording is always `{first_ts}`.

### Advent doors (signature)
Ten bulbs on one sagging cable, 56 px apart, scrolling sideways, each with its day number beneath in tabular figures. Lit = a day with a door (an owner jam was detected that day); unlit glass = "No qualifying jam recorded"; half-lit = the partial first day; today's bulb is emerald. The open door's bulb is larger with a text-colour ring. A door is a bulb, never a rounded rectangle. CORE: every bulb picks its day, so tapping it opens that day in the rewinder, and the featured door opens `{demo_event}`. STRETCH (S2): the jump from any other day's bulb to that day's worst jam.

## Do's and Don'ts

### Do:
- **Do** let one element per screen be the brightest thing, and make it the answer.
- **Do** test every deck size (DECK ONLY) at one third scale before accepting it.
- **Do** label every modelled number with the MODELLED chip, every replayed frame with the REPLAY badge, and every past detection with REPLAYED DETECTION.
- **Do** keep each gold bulb honest: a real tram stop. Only fillers are decoration.
- **Do** draw observed trams and the modelled queue as different shapes: red bulbs, an ice-blue line.
- **Do** give every slider and track a short visible label.
- **Do** keep one word per act, in every screen and in the pitch: the visitor's act is "block" / "blocked" (a whole stop too, never "closed" or "switched off"), its end is "back on", and trams in a jam are "stuck".
- **Do** keep the jam steady red and the snow off under `prefers-reduced-motion`, and keep anything that flashes under 3 times a second.

### Don't:
- **Don't** colour the wire by mode, draw a glowing line, or blur anything in the sheet.
- **Don't** use `--gold` for anything except the hero number, or make a tram gold: trams are white.
- **Don't** dash the Snowdrift, or draw the forecast in amber.
- **Don't** float chips, pills or cards over the map.
- **Don't** use any face other than Sofia Sans Semi Condensed.
- **Don't** draw buses, or draw a tram ahead of its last fix, or show a number the detector or the engine does not return.
- **Don't** add gradients, or any particles other than the optional snow.
- **Don't** type an event fact by hand (a stop name, a date, a time, a count, a line). Use a placeholder.

## Token rules and reasons (moved from the old spec section 6d)

This section is the text of the old `docs/SPEC.md` section 6d "Design tokens", moved here close to word for word on 3 Dec 2026. The values themselves are in `contracts/design/` and are not repeated here, except the Tailwind block, which has no file of its own. Three things differ from the old text, by the owner's decisions of 3 Dec: the bus flag is CORE, the STANDING rule is the new one, and section references point to the new files. Since 4 Dec 2026 the cable, gold, lights-out, Snowdrift, glow and density rules below are the fairy-light ones.

Agents take every colour, size and duration from `contracts/design/tokens.css`, `contracts/design/tokens.ts` and `contracts/design/maplibre-presets.json` and never invent design values. Source: the frontend research palette (30 Nov 2026), revised by design review 1 (1 Dec, `docs/design/`). Contrast against `--ink` is computed with WCAG 2.x. On `--surface`: gold 10.5:1, ruby 5.3:1.

### Fonts: files and measured sizes
Sofia Sans Semi Condensed (all text and numbers), SIL OFL 1.1, self-hosted via Fontsource, `latin` + `latin-ext` files (every Czech diacritic present, checked with fontTools). The two variable woff2 files measure 60.2 KB (41.5 + 18.7) [MEASURED 1 Dec, cdn.jsdelivr.net/fontsource], inside the 90 KB phone budget with no custom subsetting. Package: `@fontsource-variable/sofia-sans-semi-condensed` 5.3.0 (npm), files `sofia-sans-semi-condensed-latin-wght-normal.woff2` (41,532 B, sha256 `f00d908c2a2d0ecfa1f02b1bb1f6b14c68b6d63468876bb0432b731652371d4a`) and `sofia-sans-semi-condensed-latin-ext-wght-normal.woff2` (18,672 B, sha256 `162936f1d1a40bf5c63b31dd53d7d9a6a4403589ddba13b706edfbc469950509`); the family is renamed from "… Variable" to the `--font-ui` name in the `@font-face`.

### Rules the tokens encode
- **Wire, bulbs, jam, block, density.** "Fairy-light rules" above. No mode colour on the wire.
- **Gold.** `--gold` is the hero number and nothing else: one per screen. No pin, chip, door, label or progress bar is ever gold. Stop bulbs use `--stop-bulb`.
- **Snowdrift.** One solid ice-blue line (`--forecast`), never dashed. Its three steps differ by line width and by the printed labels `+10`, `+20`, `+30` (DOM markers at the queue front of each step: `--ink` plate, ice-blue text, 14 px, 54 px in the deck), never by dash density or hue. Every edge carries `plus_min`, the first labelled step at which the queue reaches it; edges reached later than +30 keep the +30 width. It is MODELLED; observed stuck trams are drawn as their own red bulbs on top.
- **Selection.** The selected jam, door or preset carries a text-colour ring (`--select`). One selection at a time.
- **Vehicles.** Trams only. The vehicle states are the four of `docs/SPEC.md` section 4 (MOVING, STANDING, STALLED, NO_SIGNAL): MOVING is the white spark, STALLED the red bulb, the other two as under "Map marks" above. The flag marker (CORE, row 5) is a dark core with an ice ring on a lone tram standing 10 min; a flagged bus is not drawn. The model never moves or draws a vehicle.
- **Truth labels.** The LIVE or REPLAY badge is on screen whenever vehicles are. The MODELLED chip is on screen whenever a modelled number or the forecast line is. `REPLAYED DETECTION` marks every past detection (`docs/SPEC.md` section 6f).
- **Map names.** Our own stop names sit over the lights, as text with a dark edge and no plate (`--map-name`); a basemap place label with the same name is hidden.

### Notes written inside the token files
These comments are in `tokens.css` and `tokens.ts`. They are repeated here so the reasons are in one place.
- Mode colours are for badges and metro stops only, never cable. PID: metro A green, B yellow, C red; B is lemon so gold stays unique.
- `--font-ui` uses tabular-nums for every number. `--font-num` is `--font-ui`: the hero number is the UI face at weight 800, line-height .85.
- Spacing has a 4 px base.
- Pitch mode. DECK ONLY (Meet, 360p): not built in the app; the deck copies these values. 1920x1080, Google Meet worst case 360p: every size is checked at one third (1920 -> 640): text 18 px, lines 3 px, the number 100 px. `--fs-num-long` is for a hero value of 4 or 5 characters. `--d-min` (600 ms): no ease shorter than this on screen, except caption labels (fade at most 300 ms). The QR is version 2: 25 modules plus a 4-module quiet zone on each side, 33 in all, 7.6 px each at 360p on a 756 px panel.
- Pitch map. DECK ONLY (Meet, 360p): not built in the app; the deck copies these values. On stage: no basemap, no tails, no snow, no jam pulse (the deck's phone shows the app's black basemap). One soft, wide warm halo per light (`--pitch-halo-r`, `--pitch-stop-halo-r`, in frame pixels) and dimmed cables (`--pitch-cable-o`). The stage map is the B7 lights only (B1 is photo panels, B2 a photo). One thing moves at a time; scenes change by hard cut; the clock badge shows no seconds.
- `prefers-reduced-motion: reduce` sets `--d-instant`, `--d-fast`, `--d-base`, `--d-slow` and `--d-snowdrift` to 0 ms. The jam pulse (steady red instead) and the snow do not run under it.
- `tokens.ts` also carries one budget (`goldElementsMax: 1`; there is no glow budget, because halos are the look) and the phone numbers (`pixelRatioCap: 2`, `pollMs: 10000`, `budgetJsKbGz: 620`, `budgetFirstViewMiB: 1.2`).

### Tailwind theme block
Tailwind 4.3.5 exposes the tokens as utilities in `web/src/index.css`. The block below is the frozen text of the old section 6d. It has no file in `contracts/design/`. Its values are a subset of `tokens.css` and must stay equal to it.

```css
/* Tailwind 4.3.5: expose the tokens as utilities (web/src/index.css) */
@import "tailwindcss";
@theme {
  --color-ink:#07090F; --color-midnight:#0D1526; --color-surface:#131C30; --color-line-faint:#1E2840;
  --color-text:#FFF4DC; --color-muted:#9AA6BF; --color-bulb:#FFE8B0; --color-bulb-idle:#6E6654; --color-cable:#2A3350;
  --color-amber:#FFB547; --color-ruby:#FF4D6A; --color-emerald:#3DDC97; --color-ice:#8FD3FF;
  --color-gold:#F5C542; --color-lavender:#C9B8FF; --color-dead:#2A2F3A;
  --font-ui:"Sofia Sans Semi Condensed",system-ui,sans-serif; --font-num:"Sofia Sans Semi Condensed",system-ui,sans-serif;
  --radius-sheet:24px; --ease-out:cubic-bezier(.22,1,.36,1);
}
```

### Map presets: notes
`contracts/design/maplibre-presets.json` holds the phone and desktop values, and the pitch values under `pitchOverrides` (DECK ONLY: not built in the app; the deck copies these values).
- The presets were rewritten on 4 Dec from the mockup's layers; the pitch sizes follow the mockup (owner, 5 Dec 2026). A full style built from the file passes `gl-style-validate` of `@maplibre/maplibre-gl-style-spec` 26.11.0 (5 Dec 2026).
- Layer order, bottom to top: metro line and stops, string wire, jam glow and jam wire, fillers, stop halo, stop bulb, Snowdrift, jam halo and jam bulbs, queue, dead cable (dark under-line, then dashes), dead bulbs, tram halo, tram, stuck-tram halo, stuck tram, selection ring.
- Not paint: `stopMinZoom` gives the zoom from which a stop bulb shows, by its number of lines (`rank`); below it the stop is drawn with `fillerBulb`. `glowCapFar` is already inside the two halo opacities. `tramTailPx` is the screen gap between a spark and each ghost. `tapStopPx` and `tapCablePx` are the tap targets. `dimOpacity` and `pitchJamTramHaloDim` are opacity multipliers. `deadBulbHalo` exists only under `pitchOverrides`: the one wide halo of the stall point.
- A tram feature carries `k`: 0 is the spark, 1 and 2 are its tail ghosts (S10). The halo is drawn for `k` 0 only, and the deck draws `k` 0 only. A jam bulb carries `stop` (1 on a stop bulb) and `out` (1 when burnt out; no halo).
- Every Snowdrift feature needs a numeric `plus_min`.
- `selectRing` is its own layer, filtered to the selected feature.
- A circle stroke cannot be dashed in MapLibre, so every ring is solid.

### Tiers of tokens and presets
Every token and preset is CORE except `--twinkle-min`, `--twinkle-max`, and the tail (`--tram-tail`, `tramTailPx`) (STRETCH S10), and the DECK ONLY blocks (`:root[data-mode="pitch"]`, the `pitch` object, `pitchOverrides`, `pitchJamTramHaloDim`, `vehicleFocus`), which are not built in the app. The slide between fixes is CORE; the tail is S10 (owner, 5 Dec 2026). `tramFlag` (named `busFlag` until 5 Dec 2026) is CORE (row 5) and marks a lone tram only; the old text had the flag marker as STRETCH (S5).

### Small token notes
- `--metro-c #FF7A59`, `--failed #FF4D6A` and `--jam #FF2740` are close in hue, so a jam also pulses and a dead bulb is a dark core with a ring: never colour alone.
- `--chip-modelled` and `--rail` share lavender, which is acceptable because chips carry the word "MODELLED".
- `--amber` (degraded) sits near gold and near the warm strings, so it is never on the map.
- `queue_m` is shown in metres below 1,000 and in kilometres with one decimal at 1,000 or more (1.2 km).
- The dead cable and the dead bulb's ring are called ruby but are drawn in `--jam`, as in the mockups, not in `--ruby`.

### References to copy
URLs returned 200 on 30 Nov. The full source list is `docs/SOURCES.md`.
- Mini Tokyo 3D (https://minitokyo3d.com/docs/master/, code MIT at https://github.com/nagix/mini-tokyo-3d): line colours with zoom-dependent offsets, replay mode, tap-to-track.
- Protomaps `layers()` + `namedFlavor` override pattern (https://docs.protomaps.com/basemaps/maplibre).
- PID map (https://mapa.pid.cz): PID's mode and line colour conventions [UNVERIFIED copy notes].
- Material 3 bottom sheets (https://m3.material.io/components/bottom-sheets/guidelines): visual reference only.
