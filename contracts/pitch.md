<!-- tier: deck contract, not an app component -->
# The pitch deck: contract

Tier: deck contract, not an app component. The deck is built before 9 Dec outside this repo (`~/Projects/spaceX/fairylines-research/deck/`), like the mockups. No deck file is in `contracts/`: no deck HTML, JS or CSS, no mockup, no `deck-data.json`, no storyboard image. The beat timing is `contracts/pitch.timeline.json`. The app's placeholder list, lead outcomes and honesty strings are in `contracts/placeholders.md` (sections 2, 6, 7). The Cursor Project builds nothing from this file except Part B (section 11).

Section numbers below are this file's own. Values in the form `{deck.<key>}` are keys of `deck-data.json` (section 10); this file types no event fact. The only typed example values are in the example block of section 10, and they are scripted.

## 1. What the deck is

- 60 s, fixed, one Chrome tab shared in Google Meet; no Q&A slot; the QR stays on screen after 1:00 until the host moves on.
- HTML, a 1920×1080 stage scaled to fit, click-advance plus an auto timeline, no network after load (fonts, photos, logos, QR local).
- It sells smart monitoring plus a digital twin of Prague trams, through the rewind, the automatic Better Stack incident and "block the track".
- The phone in it is a scripted simulation of interactions the real app has (section 6). The deck may add camera moves; it may not add controls.
- Hybrid phone: each phone beat (B3-B7) is a slot in `deck-data.json` (`phone`, section 10), scripted by default. A slot may instead hold a clip: a 9 Dec screen recording of the real app, trimmed to the beat so the timing never moves. A missing or broken clip falls back to scripted on its own. Section 5 holds for clips as for the scripted phone.
- The app is at `https://fairylines.app/`. The app has no pitch route and no QR.

## 2. Beats

All 7 beats and all 14 keyframes of storyboard v3 stay (01, 02, 03a, 03b, 04a, 04b, 04c, 05a, 05b, 05c, 06a, 06b, 06c, 07). Keyframe files `frame-v3-*.png` are named here, not copied. Seconds are the auto timeline; click mode uses the same order.

| Beat | Seconds | Keyframes | Spoken line (words) |
|---|---|---|---|
| B1 panels | 0:00-0:07 (7) | 01: four panels Christmas / IP Fabric / Better Stack / Cursor; labels step in on clicks: Lights / A network to map / Knowing when it breaks / Built in one day | "What do Christmas, Better Stack, IP Fabric and Cursor have in common?" (12; Yevhenii says it himself, no question text on screen) |
| B2 tram | 0:07-0:11 (4) | 02: full-bleed tram photo, static, "Prague trams." | "Prague's trams, at Christmas." (4) |
| B3 wordmark + phone | 0:11-0:19 (8) | 03a trams glide (0-3.5 s); 03b three jams appear one by one, 900 ms apart (3.5-7 s); the phone's status line counts them ("1 tram jam right now", then 2 and 3: the owner's exception in section 5.1), then the sheet shows the app Half sheet for three open jams (section 6); no stage pill | "Fairy Lines: smart monitoring and a digital twin of Prague's trams. Jams glow red." (14) |
| B4 tap, zoom, rewind | 0:19-0:30 (11) | 04a tap the `{deck.b4.stop}` jam (selects the jam; ring, hard cut to the zoomed frame, the REPLAY Half sheet rises 600 ms); 04b one swipe up to Full: the rewinder of `contracts/design/phone-sketches.md` sketch 5 (door bulbs, the whole recording, Time of day, Playback speed); 04c the Time of day thumb glides back to `{deck.b4.scrub_time}`, hard cut at release, one swipe down to Half, `{deck.b4.trams_stuck}` trams slide together; left column: the headline "Rewind: how jams build, where they repeat" (owner, 6 Dec; the stage draws no track), big `{deck.b4.scrub_time}`, "`{deck.b4.stop}` · `{deck.b4.trams_stuck}` trams stuck", label "jam began `{deck.b4.jam_start}`" | recorded: "Tap a jam. Rewind to `{deck.b4.day_label}`, `{deck.b4.scrub_time}`: `{deck.b4.stop}`, `{deck.b4.trams_stuck}` trams stuck." (11). scripted: "Tap a jam. Rewind it: an example, `{deck.b4.trams_stuck}` trams stuck." (10) |
| B5 incident | 0:30-0:41 (11) | 05a scripted open jam, sheet card "Alert sent", no REPLAY chip, stage pill "WHEN A JAM HAPPENS"; 05b drawn Better Stack card (ILLUSTRATIVE, STARTED `{deck.b5.bs_started}`), phone steps to 40 %; 05c the stage jam dot turns gold, the phone map draws the cleared stretch as a normal wire (stage tick "JAM CLEARS `{deck.b5.jam_cleared}`"), phone card "Jam cleared", Better Stack RESOLVED `{deck.b5.bs_resolved}`, `{deck.b5.duration_min}` min; headline "Opened and resolved on its own."; text `fairylines.betteruptime.com` | "Better Stack opens the incident by itself, and closes it when trams move again." (14, no number) |
| B6 block | 0:41-0:50 (9) | 06a tap ring on the `{deck.b6.stop}` stop bulb (a tap); 06b stop turns red dashed, block sheet rises, queue at +10 (the `{deck.b6.steps}` row for minute 10); 06c the "Time since the block began" thumb moves to +30, queue steps to the `{deck.b6.steps}` row for minute 30 | "What if this track closes? Block it and watch the queue." (11) |
| B7 QR | 0:50-1:00 (10), then holds | 07 QR on a white panel, `fairylines.app`, "Scan: the real app", the phone dimmed to 40 % and frozen | "Scan it. The real app, built today with Cursor agents." (10) |

Total **60 s, 76 words** (ceiling 100 words, no beat above 1.8 words/s). If a rehearsal runs over, trim inside beats in this order, never a beat: B1 labels appear at once (-1 s); B3 skips the glide (-3 s); B6 counters jump to the final number (-2 s). B7 is static from 1 s; no Q&A slot; the QR stays on screen after 1:00 until the host moves on. The QR is on screen by 0:50.

The deck draws no finger: a tap is the selection ring, a drag is the thumb moving. Keyframe starts that `pitch.timeline.json` does not give: 05b at 3.2 s and 05c at 7 s into B5, 06b at 2.5 s and 06c at 5.5 s into B6; the 03a glide runs at 40 stage px/s.

## 3. Spoken script rules

- The table lines of section 2 are the script. Counting rule: a placeholder counts as one word, a hyphenated word as one.
- The voice never states a B5 number, never says "live", "right now", "real-time" or "instantly".
- B4 uses the variant that matches `b4.source` (section 10).

## 4. Meet render rules

All sizes and speeds in this section are unmeasured until the Mon 7 Meet test; the test result replaces them here.

- Text **54 px minimum** (weight 700, flat pill, 10:1), nothing smaller on stage except logo marks; secondary text #B5BDD6. A flat pill is a stage label on `--ink` with `--r-pill` corners and no outline (DECK ONLY; the app has no pills). The phone interior is exempt from the 54 px minimum: it uses the app's sizes, and every fact the audience needs is also on stage (below).
- Headlines 112 px Fraunces 600+ (fallback Inter Tight 700); wordmark 160 px; hero numbers 200 px (4-5 characters) or 300 px (1-3), tabular figures in `--font-num` (the UI face at weight 800), changed by hard swap; URL under the QR 118 px.
- Strokes, callouts, bars and dashes **9 px (hard floor 6 px)**, no 1 px lines or borders anywhere; the stage draws no scrubber (owner, 6 Dec: the rewinder is the phone's, section 6).
- Tram dots 10-14 px, jam stretches 14 px wide, jam dots 44 px. These are stage sizes: the deck draws no stage map except the B7 lights (`pitchOverrides` in `contracts/design/maplibre-presets.json`), and the B5 jam is one 44 px stage dot. The phone map uses the app presets.
- **Hard cuts between beats**, with the only moves being single-object moves of at least 600 ms (ring then hard cut then sheet rise in B4; dot or card moves in B5, B6 and B7). **No crossfades** (caption labels may fade at most 300 ms).
- **No twinkle, no photo drift, no continuous pulse**: a jam appears with one ring over 800 ms and then holds steady (the ring starts at the `selectRing` radius, grows to 2.2 times it and fades out).
- At most 12 phone trams move at once, at most 60 stage px/s, one mover per keyframe, each keyframe still for 700 ms before and after a move.
- Phone map: 30 to 45 trams drawn with the app's `tram` and `tramHalo` presets at the app's sizes, no tails. If the Mon 7 Meet test shows the phone's trams vanish, the fix is a PR to the app presets and a re-sync, never a deck-only size.
- Phone camera and marks: the deck copies the app, with no deck-only value. B3's first view is the app's with three open jams: `fitBounds` to every `b3.jams[i]` stretch and its stuck trams, padded by the Half sheet at the bottom, the status line plus 24 px at the top and 24 px at the sides, between zoom 13 and the whole-network zoom (components 7.8 Acceptance), so every jam lies inside it; B7 has no open jam and is zoom 13 centred on `{deck.b4.stop}` in the place of `{demo_stop}`; a jam selection (B4, B5) is the app's `fitBounds` to the stretch with the sheet height as bottom padding; the B6 stop tap is the box of `contracts/design/phone-sketches.md` sketch 4. Jam and queue are drawn with the presets `jamGlow`, `jamWire`, `jamBulb`, `queue`, `cableSevered` and `deadBulb` and sketches 3 and 4, nothing else.
- Fixed phone placement as in storyboard v1 (storyboard v3's "v1 shape", the same for every beat: body 414×868 px, corner 64 px, at stage left 1170, top 62, scale 1.11; screen 390×844 px at 12, 12 inside it, corner 52 px; the B5 card sits left of the phone); flat 9 px #4B5680 bezel, no drop shadow or glow.
- **The phone interior uses the app tokens exactly** (`contracts/design/tokens.css`: Sofia Sans, `--jam`, `--ice`, `--lavender` for REPLAY and MODELLED, emerald only for "live", never for "resolved"). The DECK ONLY blocks of `contracts/design/` (tokens, presets, bulb sprite) hold the Meet-sized values the deck copies. The phone shows the app's black basemap (`--map-*`); "no basemap" in the pitch-map notes is the stage only. A clip shows the real app as recorded.
- The stage uses the deck palette (#0E1428, gold #F4C46A, jam text #FF4D4F, green #3DDC97 only on the Better Stack RESOLVED).
- A fact the audience needs is never only inside the phone; every state change carries a word as well as a colour.
- Photos B1/B2: flat colour grade, no film grain, no thin starfield lines (nodes 18 px, lines 9 px).
- Check every frame at one third scale (640×360).
- The B7 lights are 90 real stop positions taken from the vendored network (`deck/data/stops.geojson`, copied from the v4 mockups' PID data; a fixed pick, so the picture is the same on every run), drawn as warm points per `pitchOverrides`, with no wire.

## 5. Honesty

1. The deck never shows or speaks "live", "right now" or "real-time" over anything it draws. "Live" is allowed only about what the QR opens ("the real app"). Owner exception (6 Dec): B3's scripted phone shows the app's status line, "No tram jam right now" in 03a and "{n_open} tram jams right now" as the jams appear in 03b (`contracts/design/phone-sketches.md` section 10); the voice never says it, and no other beat shows it.
2. **No persistent chip.** The only labels: the app's own REPLAY chip inside the phone in B4 (lavender; it carries a date only if `b4.source` is `recorded`, otherwise it reads just "REPLAY"); the app's own MODELLED pill at 54 px beside the queue numbers in B6; **ILLUSTRATIVE** (54 px, flat pill, top right) on the drawn Better Stack card, and nowhere else.
3. A replay is called a replay wherever the phone shows one. "Alert sent" never appears under REPLAY: B5's phone is a scripted open jam, not a replay.
4. The drawn Better Stack card shows STARTED, RESOLVED and the duration, **no incident number**, and its numbers are never spoken. `fairylines.betteruptime.com` is text only; the deck never says or implies the incident is listed there. Incidents made through the API do not appear on the public page.
5. Detection is shown no faster than the detector can do it: `bs_started` is at least 4 min after `jam_start` (`contracts/detector.yaml`, E1).
6. The deck shows and speaks no lead, no open-feed claim, no median, and never labels the jam "critical" (a head plus 4 queued is `major`, `contracts/severity.md`). It says "stuck" for observed trams and "held" for the model, never "queued" for the model. The B5 open card uses the sentence of the outcome row "R, C, D, or no match" of `docs/design/DESIGN.md` "Incident card" ("We alerted Better Stack at {t_detect}, {detect_latency} after the trams stopped."), never the A or B sentences (they state a lead and the open feed).
7. Disclosure: B7 says "the real app, built today". If anyone asks, say the deck was made before the day.
8. Deck values live only in `deck-data.json` and carry `source: recorded | scripted`. Nothing from it is copied into an app screen. Logos only as supplied on the sponsors' public press pages, unaltered, with the source URL beside each file. Photos are generated or licensed.
9. The deck never calls Better Stack or any API.
10. A clip is held to every rule above: a clip that shows a LIVE badge, "right now" or a live tram count is rejected, on every beat. B7 stays scripted. Every live screen of the app shows `LIVE {hh:mm}` whenever vehicles are drawn (`contracts/placeholders.md` section 7), so in practice only a recording made in REPLAY can pass; B3, B5 and B6 stay scripted unless the recording really shows no LIVE stamp, no "right now" and no tram count. A clip is valid only if the numbers beside it on stage match it: a b4 clip needs `b4.source` = `recorded` and `jam_id` set, with `stop`, `stop_b`, `lines`, `n_queued`, `jam_start`, `scrub_time`, `trams_stuck` and `day_label` copied from the clip's screen, and the spoken line becomes the recorded variant; a b6 clip needs `b6.stop` and `steps` copied from the clip. A clip plays on through its beat's keyframes from the keyframe it starts at.

## 6. Phone parity

Every phone interaction is something a visitor can repeat in the real app. A clip slot shows the same interaction recorded in the real app; the sheet height per keyframe and the deck-only notes are in `contracts/design/phone-sketches.md` section 10.

- Tap a jam: the tap order of `docs/SPEC.md` 6a (component 7.9).
- The rewinder in Full (SPEC 6e, sketch 5): the door bulbs, the whole-recording track ("Day"), the Time of day track and "Playback speed". The app's "Jams here since" row (SPEC 6a, component 7.9) is part of the REPLAY Half sheet the deck shows in 04a and after the swipe down in 04c.
- Time of day thumb on 5-min steps (SPEC 6e): the stage hero shows `{deck.b4.scrub_time}`, the label reads "jam began `{deck.b4.jam_start}`". The thumb starts at `{deck.b4.thumb_from}` and glides back to `{deck.b4.scrub_time}`, and the whole-recording thumb moves with it (both show the same moment); the deck never shows `thumb_from` as a number. At `thumb_from` the jam stretch is drawn as a normal wire, at `scrub_time` it is red.
- Sheet card strings copied from `docs/design/DESIGN.md` "Incident card" (Alert sent / Jam cleared / Replayed jam). In B5, `{t_detect}` = `{deck.b5.bs_started}`, `{detect_latency}` = `bs_started - jam_start` in minutes, `{t_clear}` = `{deck.b5.jam_cleared}`; the card shows "Open in Better Stack" and a closed "Details" row. The drawn Better Stack card's title is "Tram jam: {from} to {to}" (`contracts/betterstack.md`).
- B6 by tap on the stop bulb, sheet title "Block the track here", hero `{held_n}` "trams held at +{m} min", MODELLED pill, "{queue_m} m of queue" (metres below 1,000, km with one decimal from 1,000), choice row "10 20 30 60 min" (`{deck.b6.block_choices}`, `{deck.b6.block_min}` selected), the preset label is `{deck.b6.stop}`, the line badges are `{deck.b6.lines}`, slider "Time since the block began", button "Switch it back on", rows between hairlines, no boxed tiles.
- No LIVE stamp and no tram count on scripted beats: the status line over the map shows only the REPLAY chip in B4. The sheet's status line ("No tram jam right now", "{n_open} tram jams right now") appears only in B3 (section 5.1, the owner's exception); 06a and 07 show the Peek sheet header only. The B4 rewinder leaves out the app's "Back to live" row (section 5.1).
- B3 shows the app Half sheet for an open jam: hero = the worst of `{deck.b3.jams}` (`contracts/severity.md` order: level, then score, then earliest `t_start`) with its line badges, blocked minutes and level; one row for each other jam directly under the hero (no card in B3); the count is the phone's status line, above the hero in Half (owner, 6 Dec: no stage pill, an exception to section 4 "A fact the audience needs is never only inside the phone").
- B7's phone is frozen, with no "live" next to it.

## 7. QR

- A fixed image of the exact string **`https://fairylines.app/`** (23 bytes) from one constant `app_url`, drawn locally with uqr 0.1.3 (backup qrcode 1.5.4), EC level M, version 2, no logo, 4-module quiet zone.
- Black modules on a **pure white** panel (cream only outside the quiet zone), panel at least **70 % of stage height (756 px)**, never inverted, no shortener (is.gd stores IP addresses, uses Google Analytics and makes link statistics public [src-40]).
- `fairylines.app` at 118 px below it.
- An alternate QR image for `https://fairylines-web.onrender.com/` is generated in advance and swapped by one key if `fairylines.app` fails the 8 Dec check. It keeps EC level M, the quiet zone and the panel, and takes the smallest version that holds its URL (version 3 for a 36-byte host).
- Check: scan off a 360p Meet receiver on mobile data and compare the decoded payload with the production URL character by character.
- The app root serves the page directly, no redirect.

## 8. Meet share rules

- Share "A tab" from a separate Chrome window with a clean profile: the only mode Google documents on the high-quality path ("only works when you present an individual tab feature in Chrome … on desktop devices. It does not work if you're presenting a full window or your whole screen." [src-38]).
- Space or the first click starts; tab audio silent (tab audio is shared by default); Do Not Disturb, Slack and mail closed, battery plugged in.
- Design for a 360p receiver (screen-share tile 250-500 kbps at 360p, 750-1,500 kbps at 720p [src-39]; indicative). "If a screen share is still, it doesn't take up any more bandwidth after it loads." (same page), so B7 is static.
- Log the outbound `frameWidth`, `frameHeight`, `framesPerSecond` and `qualityLimitationReason` from `chrome://webrtc-internals` in rehearsal (Google publishes no frame rate for a shared tab [src-41]).
- [UNVERIFIED] whether Meet offers a motion-optimised share option: check Mon 7.

## 9. Fallback

- `?auto=1` plays the timeline by the clock.
- A screen capture of it at 1920×1080, 30 fps, H.264, no audio, is `fallback/deck-60s.mp4` (the last 10 s are a still of B7); `fallback.html` plays it full-bleed in one tab; `fallback/b7.png` is the QR alone.
- Order of use: click mode, auto mode, the MP4 tab, the PNG.
- Decided at the Meet check: if the shared tab stutters or the receiver stays below 5 fps in the phone beats, use the MP4.
- Rebuild the MP4 after every deck change.

## 10. `deck-data.json`

The file lives in the deck folder, never in this repo. The deck reads every value from it.

**Shape.**
- `app_url` (exactly `https://fairylines.app/`), `app_url_text`, `status_page_text`, `alt_app_url` (`https://fairylines-web.onrender.com/`: the static service `fairylines-web` serves the app at the root; the API is `fairylines-api.onrender.com`; section 7), `use_alt_qr` (true or false: the one key that swaps the QR).
- `b3.jams[]`: three `{ stop, stop_b, lines[], n_queued, blocked_min, severity, source }`, the worst jam first.
- `b4`: `stop`, `day_label`, `jam_start`, `scrub_time`, `trams_stuck`, `jam_id` (null unless recorded), `source` (`recorded` or `scripted`), `stop_b`, `lines[]`, `n_queued`, `thumb_from` (24 h time where the Time of day thumb starts, section 6), `history` (`first_day`, `n`, `days[]`, `selected`: the "Jams here since" row), `recording` (the B4 rewinder, sketch 5: `first_ts` and `last_ts` as `D Mon HH:MM`, the two ends of the whole-recording track; `jams[]` and `gaps[]` of `{ day, start, end }`, the jam marks and the hatched gaps; the ten doors are the ten days from the day of `first_ts`: the first half-lit, a day with a jam lit, the last one today).
- `b5`: `bs_started`, `jam_cleared`, `bs_resolved`, `duration_min`.
- `b6`: `stop`, `tram_spacing_m`, `lines[]`, `block_min`, `block_choices[]`, `steps[]` of `{ m, trams, queue_m }`.
- `phone`: exactly the slots `b3`, `b4`, `b5`, `b6`, `b7`, each `{ "mode": "scripted" }` or `{ "mode": "clip", "src": "clips/<name>.mp4", "in": <s>, "out": <s> }`.
- `checked_on`: the date of the Monday lake check, or null.

The Monday lake check may replace the `b4` block with a real jam (`source: "recorded"`, `jam_id` set).

**Example (scripted: every value below is illustrative, not a recorded fact; the Render Dashboard is the final check of the `alt_app_url` host on 8 Dec, and if the host differs, the alternate QR is re-encoded, section 7).**

```json
{
  "app_url": "https://fairylines.app/",
  "app_url_text": "fairylines.app",
  "alt_app_url": "https://fairylines-web.onrender.com/",
  "use_alt_qr": false,
  "status_page_text": "fairylines.betteruptime.com",
  "b3": { "jams": [
    { "stop": "Palmovka",      "stop_b": "Invalidovna", "lines": ["3", "24"], "n_queued": 4, "blocked_min": 7, "severity": "major", "source": "scripted" },
    { "stop": "Anděl",         "stop_b": "Zborovská",   "lines": ["5", "10"], "n_queued": 2, "blocked_min": 5, "severity": "major", "source": "scripted" },
    { "stop": "I. P. Pavlova", "stop_b": "Štěpánská",   "lines": ["22"],      "n_queued": 1, "blocked_min": 4, "severity": "minor", "source": "scripted" } ] },
  "b4": { "stop": "Palmovka", "day_label": "Tuesday", "jam_start": "17:42", "scrub_time": "17:45",
          "trams_stuck": 5, "jam_id": null, "source": "scripted",
          "stop_b": "Invalidovna", "lines": ["3", "24"], "n_queued": 4, "thumb_from": "21:30",
          "history": { "first_day": "30 Nov", "n": 3, "days": ["30 Nov", "1 Dec", "4 Dec"], "selected": 1 },
          "recording": { "first_ts": "30 Nov 14:10", "last_ts": "9 Dec 12:00",
            "jams": [ { "day": "30 Nov", "start": "17:05", "end": "17:20" }, { "day": "1 Dec", "start": "17:42", "end": "17:53" },
                      { "day": "2 Dec", "start": "08:10", "end": "08:25" }, { "day": "4 Dec", "start": "16:50", "end": "17:05" },
                      { "day": "7 Dec", "start": "07:55", "end": "08:10" } ],
            "gaps": [ { "day": "3 Dec", "start": "02:15", "end": "06:40" } ] } },
  "b5": { "bs_started": "17:47", "jam_cleared": "17:53", "bs_resolved": "18:03", "duration_min": 16 },
  "b6": { "stop": "Karlovo náměstí", "tram_spacing_m": 35,
          "lines": ["2", "3", "4", "6", "10", "18", "21", "22", "24"], "block_min": 30, "block_choices": [10, 20, 30, 60],
          "steps": [ { "m": 0, "trams": 0, "queue_m": 0 }, { "m": 10, "trams": 4, "queue_m": 140 },
                     { "m": 20, "trams": 8, "queue_m": 280 }, { "m": 30, "trams": 12, "queue_m": 420 } ] },
  "phone": { "b3": { "mode": "scripted" }, "b4": { "mode": "scripted" }, "b5": { "mode": "scripted" },
             "b6": { "mode": "scripted" }, "b7": { "mode": "scripted" } },
  "checked_on": null
}
```

**Tests the deck runs on load** (it refuses to start if one fails):
- `bs_started - jam_start >= 4 min`;
- `scrub_time` is a multiple of 5 min and lies between `jam_start` and `bs_started`;
- `bs_resolved - jam_cleared == 10 min`;
- `duration_min == bs_resolved - bs_started`;
- every `b6.steps[i].queue_m == trams * tram_spacing_m` (35 m per tram, `contracts/capacity.yaml`);
- `trams_stuck >= 3`;
- `b4.source == "recorded"` requires a `jam_id`;
- `b4.thumb_from` is at least 120 min later than `b4.scrub_time`;
- `phone.b4.mode` is `clip` only if `b4.source` is `recorded`; `phone.b7.mode` is `scripted`;
- the B5 open card's sentence is the "R, C, D, or no match" row of `docs/design/DESIGN.md` "Incident card";
- `app_url` is exactly `https://fairylines.app/`;
- every `b3.jams[i].severity` follows `contracts/severity.md` from `n_queued` and the number of `lines`, and is never `critical` (section 5.6); `b3.jams[0]` is the worst jam;
- `b4.n_queued == trams_stuck - 1` (a head plus the queue), and the b4 jam is never `critical`;
- `b4.history`: `n == days.length`, `first_day == days[0]`, `selected` is an index of `days`;
- `b4.recording`: `first_ts` is before `last_ts`, and `last_ts` falls on the tenth day from the day of `first_ts`; every jam and gap has `start` before `end` (24 h times), lies between `first_ts` and `last_ts`, and none overlap; one jam is the B4 jam (`day` = `history.days[selected]`, `start` = `jam_start`, `end` = `b5.jam_cleared`); every `history.days[i]` has a jam;
- `b6.block_choices` is `[10, 20, 30, 60]` and `b6.block_min` is one of them (`contracts/capacity.yaml`); `b6.steps` minutes start at 0, rise by 10 and end at or before 60 (the example ends at 30);
- `alt_app_url` is `https://<host>.onrender.com/`; `use_alt_qr` is true or false;
- `app_url` encodes as a QR at EC level M in version 2, and `alt_app_url` at EC level M;
- `phone` holds exactly `b3` to `b7`; a clip has `src` = `clips/<name>.mp4`, `0 <= in < out`, and `out - in` at most the beat's seconds (`contracts/pitch.timeline.json`).

The B6 tram and queue figures are modelled: they stay under the MODELLED pill.

## 11. Part B: what the app owes the deck

This part is acceptance for the app (components 7.5 and 7.11), not for the deck.

- (a) The app at `/` is what the QR opens: first paint is the skeleton plus sheet; with no open jam the hero reads "No tram jam right now", so the deck promises no red jams on scan.
- (b) The featured door "Replay {demo_event}" is on the first screen when no jam is open. If the Monday lake check confirms the deck's jam as a real owner jam, the owner pins it as the first replay post at M3 so the door is the deck's B4 jam; otherwise the deck's story is "an example".
- (c) Replay post = create then resolve at once, as the first replay post of the day, after the final deploy and at least 120 s after the last boot (`contracts/betterstack.md`). The 200 body must show `state: resolved` and `resolved_at` set; if not, post again once (it sends only the resolve). Then check the incident in Better Stack.
- (d) Order after the final deploy: replay post and its check of (c), then `warm.sh` over `contracts/warm-urls.txt` (check `CF-Cache-Status: HIT`); warm again shortly before the pitch; open the QR on one iPhone and one Android on mobile data.
- (e) Freeze: no deploys, Blueprint syncs, plan changes or restarts from before the presentations until the QR window closes; **the QR window runs from the start of B7 until the end of the judging session.**
- (f) The Pi's uploads are paused around the presentations.
- (g) Rehearsal incidents keep `[TEST]` and are deleted afterwards (`contracts/betterstack.md` section 10); the replay incident is not a rehearsal and stays.
- (h) Two full Meet rehearsals before the 16:30 freeze, receiver on mobile data, stopwatch 60 s or less, QR visible by 0:50 and scans off the receiver.
- (i) At about 16:00 compare the real app with the deck's parity sheet (`deck/out-parity/parity-<commit>.png`) beat by beat, minus the list in `phone-sketches.md` section 10. A difference is fixed on the side that departs from `phone-sketches.md` and `DESIGN.md`: an app bug in the app before the 16:30 freeze, a deck difference through `deck-data.json` or a clip. No app change is made only to match the deck, and none after the freeze.
