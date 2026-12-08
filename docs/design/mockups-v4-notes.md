# Mockups v4: what changed and why

Pitch items (decision 14 'Pitch', open questions 1 and 3, answers 8, 9, 13) are superseded on 5 Dec by the pre-built deck; the app has no `/pitch`.

Date: 4 Dec 2026. The owner approved a new look from clickable mockups. This note lists the decisions, the measurements and the points still open. The rules themselves are in `docs/design/DESIGN.md`, "Fairy-light rules"; the values are in `contracts/design/`.

## Where the mockups live

`/Users/volkovyy/Projects/spaceX/fairylines-research/mockups-v4/` on the owner's machine. They are not in this repo and are not app code. Sources used: `tokens.proposed.css` (tokens), `map.js` (map layers), `kit.js` (sheet wording, incident card sentences), `pitch.js` and `pitch.css` (pitch frames), `block.js` ("Block the track here"). All positions and counts in the mockups are sample data.

## The 15 decisions

1. **Fairy-light look.** It replaces the "No Glow Rule" and the matte cable. A tram line is a thin wire with a soft warm bloom. Three tiers of light at zoom 13: gold stop bulbs, small dim fillers, trams as white sparks (their two tail ghosts are STRETCH, S10). Glow is capped at low zoom. The basemap is near-black. Light snow is optional and off under `prefers-reduced-motion`.
2. **Bulbs are real tram stops.** A stop is all tram platforms sharing one `stop_name` (284 names). Platforms more than 110 m apart get a bulb per street (313 bulbs). At low zoom only busy stops show; hidden stops are drawn as fillers.
3. **Jam.** The stretch between two stop bulbs turns red and pulses slowly (since 5 Dec 2026; the mockup's 140 ms flicker broke WCAG 2.3.1); stuck trams are red bulbs queued inside it.
4. **Forecast in ice blue.** Amber vanished against the warm strings.
5. **Block the track here.** A stop bulb blocks the whole stop; the wire between two stops blocks one direction. Tap targets: 20 px for a bulb, 10 px for wire. After the block ends the sheet says "{name}: back on", "Queue gone by +{N} min" and "Back to live map".
6. **Trams only on the map.** Metro is not drawn in CORE (owner, 7 Dec). Buses are not drawn.
7. **Trams slide (CORE).** One update behind, never ahead of the last fix. Tails are STRETCH (S10) and the first thing dropped if fps falls (owner, 5 Dec 2026). Measured with tails on, see below.
8. **Desktop fits the tram network** (`fitBounds`, padding for the sheet). Zoom 11 is a phone and budget rule only.
9. **Doto is dropped.** It read as broken at phone size. The hero number is Sofia Sans Semi Condensed, weight 800, line-height .85. "The 44 Pixel Rule" is gone.
10. **Every slider and track has a short visible label.**
11. **Incident card in plain words.** One sentence per state plus "Open in Better Stack". The strings posted to Better Stack are unchanged and sit under a collapsed "Details" row.
12. **Stop key for closures stays `area:{stop_id}`.** Three wording edits only (`contracts/openapi.yaml`, `contracts/components.md`).
13. **Phone first view:** zoom 13 on the stop area of `{demo_event}`; `{demo_stop}` until it is confirmed at 13:45 (owner, 5 Dec 2026: no typed stop name; `contracts/placeholders.md` section 2). With one or more open jams it frames them (each stretch and its stuck trams), padded by the sheet at the bottom, the status line plus 24 px at the top and 24 px at the sides, between zoom 13 and the whole network (owner, 5 Dec 2026 evening: a monitoring view; `contracts/components.md` 7.8 Acceptance).
14. **Pitch over Google Meet (worst case 640x360).** Trams only, "TRAMS MOVING, EACH ONE A LIGHT", the mission line on B1, every tram cable in B1 and B2, 10 px tram points, new B3b, B3c, B4, B5 and B6 strings, one soft wide halo per light.
15. **`.gitignore`** lists `.DS_Store`.

## Measured frame rates

| Device | Result |
|---|---|
| Laptop, Intel Iris Plus 645 | 60 fps at 384 trams |
| Owner's iPhone | 50 fps at 380 trams with tails, replay 10x (41 to 45 fps before the tails) |
| The bar | 30 fps |

## How the mockup differs from the wording of the decisions

- There is no glowing line. `map.js` says a glow line would stack into a blob on shared track, so the "bloom" is the stop halos (`stopHalo`). Only a jammed stretch has a blurred line (`jamGlow`). There is no `stringGlow` preset.
- "Ruby" dashes and rings are drawn in `--jam` (#FF2740) on `--night`, not in `--ruby` (#FF4D6A). The presets follow the mockup.
- The pitch also gives the stall point one wide red halo (128 px, `deadBulbHalo`) and dims tram halos to 0.3 in jam frames. Both are in the presets.
- Tokens left out on purpose: `--sample-tag`, `--fs-12` (harness only), `--trams-evening`, `--trams-peak` (sample counts), none of the two disputed values any more: `--sheet-half:48dvh` and `--pitch-dim:.4` went into `tokens.css` on 5 Dec 2026.
- `tokens.ts`: `glowElementsMax: 0` is removed with no replacement, because halos are now the look and no cap was decided. `goldElementsMax: 1` stays; it means the `--gold` token.
- Presets kept as they were, because the mockups show no new look for them: `vehicleStanding`, `vehicleNoSignal`, `vehicleFocus`, `busFlag` (renamed `tramFlag` on 5 Dec 2026), `lantern`. Removed: `cable`, `bulbIdle`, `bulbLit`, `vehicle`, `busMinZoom`, `tailMinZoom`.
- The UI font size is now stated as 60.2 KB. That is the two old Sofia measurements added (41.5 + 18.7), not a new measurement.
- The rewritten presets parse as JSON, and a full style built from them passes `gl-style-validate` 26.11.0 (5 Dec 2026).

## Values that are missing

- Snowdrift line widths by zoom: the mockup uses 8, 6 and 4 px at every zoom. The old low-zoom widths (4, 3, 2) are gone.
- `fitBounds` padding for desktop: the mockup has numbers (`go.js`), but no decision names them, so no contract carries them.
- The tram-only count is `{trams_now}`: rows of `v` in the live file whose `vehicle_id` starts with `service-0-` (decided 5 Dec 2026, `contracts/placeholders.md` section 2).

## Owner decisions, 5 Dec 2026

- **Tiers.** The tram slide is CORE. Tails are STRETCH (S10).
- **Bus flag.** Listed, never drawn. The marker is for the lone-tram flag only.
- **Sheet.** Half is 48dvh in the app, 60dvh only once a block is set. The rewinder mockup page, which uses 60, does not follow this rule (owner, 5 Dec 2026); the mockups were not changed. Height = the smaller of that share and the space under the status line; the content scrolls and the pinned button never covers the last row.
- **Replay in the app.** The Day track shows the replayed day and the pinned button is "Back to live" instead of "Block the track here".
- **Words.** The visitor's act is "block" / "blocked" (a whole stop too); its end is "back on"; trams are "stuck" everywhere, the pitch included (`{area_trams} TRAMS STUCK NEAR {area_name}`).
- **Road names stay** on the phone map. The stamp and the attribution get a subtle dark backing.
- **Small labels above headlines stay**: they say which mode the screen is in.
- **Pitch.** B2 map dim 40 %. The "+10" label of B4 sits beside the forecast line, not on it. Halo, soft or hard: the owner tests both in a real Meet call.
- **Incident card sentence.** The city-alert part follows `official.outcome`: A "…The alert appeared in the city's open feed {lead_min} min later.", B "…The city's open feed already had it; we confirm it.", R, C, D, or no match "We alerted Better Stack at {t_detect}, {detect_latency} after the trams stopped.", with `{detect_latency}` read "4 min 40 s". The featured replay card has no outcome clause: "Our detector would have fired at {t_detect}. No Better Stack incident existed then. This incident is a replay." Replayed detection uses the exact honesty string of `contracts/placeholders.md` section 7. Exact strings: `docs/design/DESIGN.md`, "Incident card". Whether the Palmovka jam of 1 Dec has a matched alert is not checked yet: that needs the lake.

## Open questions for the owner

- **Pitch halo, soft or hard.** A deck test due Mon 7 (default soft 36/64 px, hard ready). A 640x360 screenshot shows size, not what Meet's video compression does to a soft fade. The mockup has both: `pitch.html?beat=b1` (soft: 36 px and 64 px, full fade) and `pitch.html?beat=b1&halo=hard` (15 px and 24 px, blur .15, opacity .4 and .45; key H toggles). The values are the `--pitch-halo-*` tokens.
- **Sample detection time.** The pitch mockup B3b shows 1:40, the gap between the sample "jam began 17:42:30" and "detected 17:44:10". Sample data only.

Answered by the owner on 5 Dec 2026 (the numbers are those of the earlier list):

1. DECIDED: a flagged bus is listed and not drawn; the marker is for the lone-tram flag only, preset `tramFlag`. Bus NO_SIGNAL (S5) is counters only, never drawn (`docs/STRETCH.md` S5, `contracts/design/bulb-sprite.md`, `DESIGN.md`).
2. DECIDED: keep `{custom-domain}/` (the app root since 5 Dec). The mockup's `lights.example/go` is a stand-in.
3. DECIDED: the B5 slider strings `START`, `+60 MIN` and the value `+{m} MIN` are listed.
4. DECIDED: `maxAnimatedVehicles` and `tweenMs` are removed; each slide lasts until the next update (`DESIGN.md` "Motion", `contracts/components.md` 7.8). Twinkle is S10 in `docs/SPEC.md` line 214 too. The fps rows of `contracts/components.md` count trams.
5. DECIDED: `{trams_now}` replaces `{vehicles_now}` everywhere (`contracts/placeholders.md` section 2); it is spoken after "about", rounded to the nearest ten.
6. DECIDED: the card sentence follows `official.outcome` (above, and `DESIGN.md` "Incident card").
7. DECIDED: Half is 48dvh in the app, 60dvh only once a block is set; `docs/SPEC.md` line 180 says so.
8. DECIDED: pitch B2 dims the map to 40 % (`--pitch-dim`). `dimOpacity` (25 %) stays for the B3a trams outside the corridor.
9. DECIDED: the pitch presets follow the mockup (`DESIGN.md`, "Map presets: notes").
10. DECIDED: `{bs_status}` is shown as Better Stack returns it. `{from_name}` and `{to_name}` are in the placeholder list.
11. DECIDED: the `pixelRatio` cap stays 2 (`contracts/components.md`, "Phone performance budget"). The mockup's cap of 3 was not changed.
12. DECIDED: map labels use the Label style (14 px); the 17 px floor is for body text (`DESIGN.md`, "Typography").
13. DECIDED: the B1 mission line is in the text colour, not gold. The mockup still draws it gold.
14. DECIDED: in replay a tail (S10) takes its direction from the tram's own movement.

Still contradicting the decisions, not changed in this round:

- `docs/SPEC.md` section 6f (the card table, lines 238 to 244) lists the stored lines as the card itself; in the app they now sit under "Details", under the title and the sentence.
- `docs/design/IMPECCABLE-CRITIQUE.md` is a dated review record and was left as it is.
- The mockups still draw the 140 ms jam flicker, a gold mission line, a rewinder Half of 60 and a `pixelRatio` cap of 3. They were not changed.
- The deck must not copy `pitch.js`'s flicker, the gold mission line or any continuous jam pulse. A deck jam appears with one ring and then holds steady.
