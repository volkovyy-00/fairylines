# Impeccable critique and shaped direction: Fairy Lines

> Dated record, not a build source. This review of 1 Dec 2026 describes an earlier design; several features it names are not part of the product. `docs/SPEC.md` and `contracts/` are the only sources for the build.

Method: dual-agent (A: independent design review · B: detector run), synthesised 1 Dec 2026 with Impeccable 4.12.1.

**What was reviewed.** `baseline.html` in all five states (`?s=half|peek|kill|full|fullscroll`, 390×844), the six `baseline-*.png` renders, the five stale mockups, and `docs/SPEC.md` sections 6, 6a to 6d and 8 at commit d5cb812. The baseline is a throwaway mockup built literally from the spec with fake data, so every finding is tagged **[SPEC]** (a defect in the spec or tokens) or **[MOCK]** (an artifact of the mockup, not billed to the design).

**What was not.** `/pitch` has no runnable baseline: that part is a review of spec text and two stale mockups, with no detector run. No browser overlay was injected (unattended run). No recorded data was used anywhere; the tram-stop figures come from the public timetable.

## Design health score (phone `/go`)

| # | Heuristic | Score | Key issue |
|---|---|---|---|
| 1 | Visibility of system status | 3 | LIVE stamp and staleness rule are right; no selected-row state, and the kill sheet shows three truth labels at once |
| 2 | Match with the real world | 2 | Halo, bulb and string are never explained; "evidence rows", "MCP", "strongest detected anomaly in the recorded sample" are engine language |
| 3 | User control and freedom | 2 | The sheet ignores swipes; its only control is a 28 px handle |
| 4 | Consistency and standards | 2 | One gold hex means 14 things; "min" is set four ways; the filled pill is a label and the outlined box is the button |
| 5 | Error prevention | 3 | No automatic location prompt, venue fallback; but stop targets are 6 px across |
| 6 | Recognition rather than recall | 2 | Kill a bulb has no entry on the first screen; halos have no legend |
| 7 | Flexibility and efficiency | 2 | Deep-linkable state and three origins; an arbitrary stop can only be hit on the map |
| 8 | Aesthetic and minimalist design | 1 | The default map averages 4.8 stacked halo fills per pixel, plus glow on every line, stop and ornament |
| 9 | Error recognition and recovery | 2 | Zero open markets, a walk-only result and API failure are not specified |
| 10 | Help and documentation | 1 | The only explanation is an About block at the bottom of the Full state |
| **Total** | | **20/40** | **Acceptable, at the bottom of the band** |

Cognitive load: 5 of 8 checklist items fail (high). The first screen offers 18 tappable things with no stated first action.

## Design specificity verdict

**Review.** The baseline is a generic dark transit map with a Material bottom sheet and a gold filter over it. The fairy-light idea is written in the spec and absent from the picture. The presets draw a coloured 1.2 px line with a coloured 6 px glow, which is a neon metro diagram, then put a dot on it every 28 px. Those dots are not stops: 28 px is 280 m at city zoom and 47 m zoomed in, so the number of "bulbs" on a string changes with zoom and most of them cannot be killed. The glossary says bulb = stop; the render says bulb = texture. The one authored element, the reach halo, is drawn nine times at once and turns a dark product khaki.

**Detector.** 10 warnings, no errors. Six `text-occlusion` (map labels hidden under the LIVE badge or the sheet: half 1, full 1, fullscroll 4), two `nested-cards` (the anomaly card inside the sheet), one `overused-font` (Inter) and one `dark-glow` (the LIVE dot), the last two from the source scan only. `peek` and `kill` returned nothing, which means no rule fired, not that they are clean: the detector does not judge layout. `npx impeccable detect` gave byte-identical output to the bundled launcher on all five URLs. The occlusion findings are partly a mockup artifact (no label collision engine) but point at a real spec gap: nothing says how many labels the map shows or how chrome is kept off them.

The two assessments agree where they overlap: the detector's font and glow warnings are the mechanical shadow of the review's main complaint.

## What is working

- **The row is a real answer.** Market, ETA as the largest numeral, line badge, next departure, closing countdown, closed markets filtered out. "Answer before map" holds inside the sheet.
- **Truth labelling.** LIVE with its age, a MODELLED chip that carries the word and not only a colour, timetable time shown apart from observed delay.
- **The dead bulb is shape-coded** (grey core, ruby ring), so it survives colour blindness and the ruby/metro C clash.

## Priority issues: phone

**[P1] 1. Nine stacked halos destroy the default map. [SPEC]**
At city zoom no visible map pixel is free of halo and 78 % sit under four or more. Map-label contrast, quoted as 5.3:1 against ink, is 2.3:1 under four halos. The rims form a Venn diagram that answers nothing the user asked. *Fix:* one halo at a time, for the selected market, in warm white. → 6d halo rule, `reachHalo`.

**[P1] 2. Kill a bulb is neither findable nor legible. [SPEC]**
Nothing on the first screen offers it. When it runs, nine radii change at once on a map that still looks the same afterwards, and at the mockup's camera the "before" ring is entirely off screen, so the tween shows rims entering the frame. The product principle is one cause, one effect; the screen shows one cause and nine effects. *Fix:* a "Kill a bulb" row on the first screen; one halo; fit the camera to the old ring first; leave a ruby ghost ring at the old reach so the loss is a visible band that needs no motion. → 6a, `reachGhost`.

**[P1] 3. The sheet does not deliver its own contract. [SPEC]**
Three-line rows mean 2.6 rows fit in Half, so Old Town Square (row 4, the market every visitor knows) is hidden with no scroll cue. The third origin chip is off screen, against "equally prominent". A swipe does nothing. `touch-action:none` "on the sheet" would make the Full state unscrollable if an agent takes it literally. *Fix:* one hero plus single-line rows; origins as a row inside the sheet; swipe accepted; the body is the scroller. → 6a.

**[P1] 4. The fairy-light metaphor is not in the picture. [SPEC]**
Coloured glowing wire, decorative dots, and three glow systems at once. A tram, a tram stop and a decoration are the same cream dot. *Fix:* matte dark cable, bulbs only at real stops, one glow per screen. → 6d rules, `cable`, `bulbIdle`, `bulbLit`.

**[P2] 5. Gold has no meaning left, and the type is inconsistent. [SPEC]**
`#F5C542` is the halo fill, halo rim, route, ornament, market label, selected chip, "8 of 9", "+6 min", selected door, progress bar and metro B. The phone's mono font is a digits-only subset, so "+", the space and "min" in the same span fall back to the phone's own monospace. *Fix:* a gold budget of three; metro B becomes lemon; one text face with tabular figures and one numeral face for hero numbers. → 6d.

## Priority issues: `/pitch` (spec text and stale mockups only)

A 360p viewer sees 640×360, so every token is divided by three. Real video does worse than this arithmetic on thin saturated lines over black.

| Token | at 1080p | at 360p | Verdict | Proposed |
|---|---|---|---|---|
| `--fs-body` | 40 px | 13 px | Marginal | 54 px (18 px) |
| `--fs-num` | 120 px | 40 px | Survives, but it carries the whole demo | 300 px (100 px) |
| `--fs-url` | 80 px | 27 px | Survives | 118 px (39 px) |
| `--line-min` at `--dim-others` .15 | 8 px | 2.7 px at 1.2:1 | Fails on contrast | 9 px flat `--cable`; other strings not drawn |
| `--route-hi` | 14 px | 4.7 px | Survives | 18 px (6 px) |
| `--halo-rim` | 6 px | 2 px | Fails as the hero; the .10 fill is 1.17:1 | 9 px rim, .16 fill, 6 px ghost ring |
| `deadBulb` ring (no override) | 2 px | 0.7 px | Dies; the cause of the demo is sub-pixel | 30 px core, 9 px ring |
| `bulbCore`, `lineBulbs`, `bulbHalo` (no override) | 3 px / 28 px pitch | 1 px dots | Shimmer; `bulbHalo` breaks "no glow" | idle bulbs 9 px, no glow layers at all |
| `lineGlow` override | 16 px at .25 | 5 px | Contradicts "no bloom or glow" | deleted |
| `--d-halo` with `--ease-out` | 2 s | | Most travel happens early, so it reads as a jump at low frame rates | `--ease-inout` |
| `--qr-min-vh` | 60vh | 5.8 px per module | Thin margin | 70vh (6.8 px per module) |

- **[P0 for the pitch] A. The hero effect is the weakest thing on the frame.** An invisible fill and a 2 px rim that jumps. Stale mockup 03a shows no halo at all, only a pin and "−38 %". Stage three held stills: full ring; shrink; small ring inside the ghost ring with the number.
- **[P1] B. The cause is unprotected.** The dead bulb and ordinary bulbs have no pitch override, and agents "never invent design values".
- **[P1] C. The pitch frame is Google Maps.** With other strings at 15 % and bulbs that do not survive, what remains is a dark street map, a thick yellow route and a teardrop pin. Drop the basemap in `/pitch`; draw only the corridor as cable and fat bulbs.
- **[P2] D. Twenty seconds carry four beats** against "one thing moves at a time". This is section 8, outside this PR; raised as an open question.
- **[P2] E. End card.** The QR and URL survive; the tagline (10 px received) and the garland (under 1 px) do not.

## Density: about 1,300 vehicles

The baseline draws 8 lines and no vehicles, so it cannot show this failure; it has to be computed. Section 6c gives each vehicle three stacked circles (core, halo, bloom). At zoom 10 a bloom of radius 14 px is 616 px². 1,300 of them is 800,000 px² on a 329,000 px² screen: bloom alone covers the screen 2.4 times, before stops (which get the same three layers and outnumber vehicles) and before the market halos. Central tram streets carry 5 to 8 lines, each with its own 6 px glow at 35 %; six stacked are 92 % opaque. The result is an even cream haze with a 30 fps problem.

Rules proposed instead (6d, density rule): vehicles are flat warm points, 1.2 to 4 px by zoom, buses at half opacity, tails only from zoom 14; stops are unlit glass unless on the route; bus cable hides below zoom 13; cable is one matte colour, so overlapping lines cost nothing; labels are limited to the selected market, the origin and a killed stop until zoom 13.5. A proof render drawn this way, with 1,300 vehicle points in view (more than a real city-zoom view would hold), 29 tram and metro cables with their stops, and bus cable hidden, stays dark and readable (see below). The arithmetic agrees: 1,300 flat points of radius 1.8 px cover 13,200 px², 4 % of the screen, against 240 % for the bloom.

The review went further and suggested hiding vehicles on the first screen until the map is touched. That is not adopted here because the brief asks for full density on screen; it is a fallback if the rehearsal misses 30 fps.

Two more places where this proposal overrides the review, on purpose: the review wanted the route in warm white and gold kept for markets alone, while the proposal keeps the route gold as part of a three-element "destination" budget (the brief asks for a gold budget, not a gold ban); and the review wanted modelled figures in lavender, while the proposal sets the cost of a kill in ruby with the lavender MODELLED chip beside it.

## Persona red flags

- **Casey (distracted, one hand):** swipes the sheet, nothing happens. Third origin off screen. Never finds kill.
- **Jordan (first-timer):** no sentence says what this is. "MODELLED SCENARIO" is the only filled pill and looks like the button. "hours may vary" on the top result reads as "this may be wrong".
- **Riley (stress tester):** opens it at 22:05 and gets an unspecified empty state. Stands 300 m from Tylovo and is offered a 6-minute tram for a 4-minute walk. Kills a stop on no market route and nothing visibly changes.
- **The scanner (in the room, one glance):** has the answer in about 3 s, but nothing on screen ties it to the pitch just watched, and nothing gives a reason to stay ten more seconds.
- **The 360p juror:** sees a yellow line, a big number and the word MODELLED, and takes the rest on trust. The dying bulb is 0.7 px.

## Minor observations

- The advent doors are ten navy rectangles with borders at 1.24:1: tab chips, not doors. The strip opens on 30 Nov, the weakest day, with the selected door and "today" off screen.
- "Restore stop" is an admin verb for the end of the hero moment.
- The weather pill has the same weight as the LIVE badge but is rank 5 in the Christmas layer.
- Emoji and Unicode icons will vary across webviews; the contracts should name four or five SVG icons.
- "closes in 2 h 02 min": drop the zero padding.
- [MOCK] The black slab in the fullscroll PNG is a class-name collision in the mockup (`.replay`), so the REPLAY badge has not actually been reviewed.
- [MOCK] The baseline has no `@font-face`, so its glyphs are whatever was installed locally.

## Kill-a-bulb stop: candidates

The demo uses a busy tram stop, not a metro station. The recording is not in this repo and the recorder folder is off-limits, so these come from the **public PID GTFS timetable** (`data.pid.cz/PID_GTFS.zip`, feed valid 1 to 14 Dec 2026), for Wed 9 Dec, departures 17:00 to 19:00. A first pass looked at tram detours only; it was replaced by a model of tram, bus, metro and walking that uses the product's own halo definition (250 m cells from which a market is reachable in 20 minutes). The owner then set the order below and dropped the "at least 600 m from metro" preference.

| Order | Stop | Trams per hour | Lines | Nearest metro platform | Estimated halo loss |
|---|---|---|---|---|---|
| 1 (primary) | **Štěpánská** | 99 | 4, 6, 10, 21, 22 | 467 m | Tylovo náměstí −11.6 % (reach 2,742 → 2,578 m, 44 cells); 9 to 12 % across every setting tried |
| 2 | **Malostranské náměstí** | 74 | 12, 15, 20, 22, 23 | 524 m | Kampa −15.2 % (1,403 → 1,293 m, 15 cells); 0 % at a 15-minute reach, 32.9 % at 25 |
| 3 | **Újezd** | 103 | 9, 12, 15, 20, 22, 23 | 1,106 m | Kampa −14.1 % (1,403 → 1,300 m, 14 cells); 2.6 % at 15 minutes, 18.6 % at 25 |

What this means for the design:

- **The halo shrink is secondary.** Metro lets riders bypass most tram kills, so the halo loses about 100 to 165 m of radius. The kill moment is carried by the dark segments, the overloaded segments and the stranded stops.
- **Štěpánská is the robust one.** It has the largest absolute loss of any stop without a metro station in it, and it holds across reach times and stop groupings.
- **The two Kampa figures are fragile.** Kampa's halo is mostly walk-only (69 of 99 cells), so they rest on about 15 cells and swing with the settings. Part of the Malostranské náměstí figure is a market-entry effect, not severed lines.

Limits: this is a frequency model (half-headway waits, median run times, no timed transfers), with straight-line walking × 1.3, so the river and the Petřín slope are ignored. One 250 m cell is 0.2 to 1 % of a halo. **Only the real engine can confirm the choice; test all three on the day at `{pitch_ts}`.**

## Shaped direction for the first screen of `/go`

Status: proposed and unconfirmed. The direction was pinned by the brief (dark cable and warm bulbs, one hero, halo rules, a gold budget, one font pair, doors as bulbs), so no alternatives were generated. Full system in `DESIGN.md`.

1. **Job.** Someone who scanned a QR ten seconds ago wants the fastest open market, and should then be tempted to kill a bulb.
2. **One hero.** The minutes to market #1, 84 px, in gold, drawn in bulbs (Doto, a dot-matrix face). Left of it the market's name at 32 px; under it one line: line badge, departure, walk, closing time. Markets 2 to 4 are single 56 px rows. Pinned to the bottom of the sheet is "Kill a bulb: {stop}".
3. **The map says the same thing once.** Matte dark cable, unlit stops, about 400 flat vehicle points, and exactly one lit thing: the gold route to market #1 ending in its lantern, inside the one halo. Nothing floats over the map but the LIVE stamp; origins move into a "From" row in the sheet.
4. **Halo.** One at a time, warm white, 7 % fill and a 1.5 px rim. After a kill it shrinks and leaves a ruby ghost ring at the old reach.
5. **Gold budget.** Three elements: lantern, route, hero number. One blurred glow: the lantern.
6. **Type.** Sofia Sans Semi Condensed for all text (fits long Czech names in a 390 px row) and Doto for hero numerals at 44 px and above. Both OFL, both cover every Czech diacritic, 65.6 KB together as variable woff2, measured. Neither is on Impeccable's overused list; Inter and Fraunces are.
7. **Doors as bulbs.** In the Full state, ten bulbs on one cable: lit = anomaly recorded, unlit glass = none, half-lit = the partial first day, emerald = today.

**Proof.** A throwaway render (`~/fairylines-design-scratch/proof/direction-proof.html`, states `?s=first|kill|pitch|pitchqr`; synthetic network and numbers, not app code, and not in this repo) was checked at 390×844 and, for `/pitch`, at 1920×1080 shrunk to 640 px with heavy JPEG compression: the ghost ring, the number, 54 px text and 9 px lines all stay readable. It corrected the direction twice. Doto at 30 px reads thin and grey, hence the 44 px rule. And the first sheet layout did not fit in 50dvh, the same defect as issue 3; at 60dvh the hero, three rows and the kill row fit at 844 px tall with the 34 px safe-area inset, so `--sheet-half` moves to 60dvh. Stop names and numbers in the proof are illustrative.

**Honest risks.** Doto is a display novelty: if the room finds the digits hard to read, swap `--font-num` to Sofia Sans 800 and nothing else changes. Warm-white-only strings give up PID's familiar line colours on the map (they stay in badges and metro stops). The ghost ring is solid, not dashed, because MapLibre cannot dash a circle stroke, and at 1 px on the phone it is faint; it may need 1.5 px after the rehearsal.

## Owner decisions after the review (1 Dec)

These override anything above that says otherwise.

- **Vehicles are never hidden.** `/pitch` shows all of the roughly 1,300 as flat 6 px warm points, with no bloom and no tails, over corridor cables only. The "hide every vehicle in pitch" override is withdrawn.
- **The kill moment shows more than the halo, using only what the engine returns:** dead segments go dark, overloaded segments thicken in amber, stranded stops go hollow, then the halo shrinks. No "trams held" count or any other number without an engine field behind it.
- **Kept:** the route stays gold, Doto with the 44 px rule, the Half sheet at 60dvh.
- **The rest of the spec was brought in line** (sections 1, 2, 5, 6b, 6c, the Christmas layer, 7 and 8), so the kill preset is the placeholder `{preset stop}` everywhere.
- **Kill preset, in order: Štěpánská (primary), Malostranské náměstí, Újezd.** No 600 m rule. A tram-stop kill moves a halo by only 100 to 165 m of radius, because metro still reaches the same area, so the halo is secondary. Confirm on the day with the real engine.

## Questions to consider

1. If the halo is the hero, should the landing map show it at all before anyone acts? This proposal shows one; zero is the bolder answer.
2. Does the phone need a basemap? Cable and bulbs on pure ink with only the river could not be mistaken for a map app.
3. For the 360p viewer the number carries the demo. Should the pitch frame be designed number-first, with the map reduced to five fat bulbs?
4. Section 8 fits four beats into twenty seconds. Which one goes?

Questions skipped: unattended run; the brief pre-answered the product questions and fixed the order of work, so the choices above are stated as proposals in the PR instead of being asked one by one.
