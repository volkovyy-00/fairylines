# Product

<!-- impeccable:product-schema 1 -->

Source: `docs/SPEC.md` (v4) and the contracts it points to, plus the owner's decisions of 3 Dec 2026 (including the evening review round). Nothing here was collected in a live interview; the owner supplied the answers in writing. Facts marked *(inferred)* come from the spec, not from the owner's own words.

## Platform

web

## Stack

Decided in `contracts/components.md` (stack and versions), not here: React, MapLibre GL JS 6 on a PMTiles basemap, Tailwind 4.3.5, FastAPI behind it. No application code exists before 9 Dec 2026.

## Users

- **Primary: people in the room at the Cursor Prague Hackathon (9 Dec 2026), on their own phones, in their first minute.** About 50 of them scan a QR at the end of a 60-second pitch and land on the app. They are in a venue at Kateřinská 40, on mixed iOS and Android, possibly inside an in-app webview *(inferred from the spec's webview and device requirements)*. They did not ask for an app and will give it one glance *(inferred)*.
- **Their job, in order:** (1) "Is a tram jam on right now, and how far will the queue reach?" (2) "What happens if I block this stretch of track?" (3) "What did the worst jam of a past day look like?"
- **Secondary:** the jury over Google Meet watching a pre-built deck (not part of this product).
- **Tertiary:** the presenter (the owner, solo): the deck runs 60 s.

## Product Purpose

Fairy Lines is a smart monitoring and digital twin platform for Prague trams. Every tram is a moving light and every tram stop is a bulb on a string. It watches for tram pile-ups, opens and resolves a real Better Stack incident by itself behind guards, and shows the Snowdrift: how far the queue behind the blocked track reaches at +10, +20 and +30 minutes. Anyone can block a stretch of track and run time forward, or rewind to any recorded moment since 30 Nov 2026. The words for it are monitoring and twin. Success on the day: the jam status is on a phone within 3 seconds of the scan (`docs/SPEC.md` section 6a; the phone performance budget is in `contracts/components.md`), and someone in the room blocks a stretch without being told to *(inferred)*.

## Positioning

Smart monitoring and digital twin platform. It is not another map app. Two things a neighbouring product cannot truthfully copy: the network has been recorded every 10 seconds since 30 Nov 2026 and is still streaming, and the detector and the queue forecast run on that data, at any recorded moment. Trip planners tell you the way; Fairy Lines shows what the city depends on: the lines that share one stretch of track.

## Operating Context

- The app at the root `/` (phone, primary, CORE): opened from a QR, no redirect, no sign-up, state in the URL. Dark room, phone held in one hand, attention measured in seconds. With `t` in the URL it is the rewinder.
- Desktop app: the app in a wide window. In CORE it shows the phone layout. The sheet as a fixed right column is STRETCH (S0f). Rails and extra panels are STRETCH (S9).

## Capabilities and Constraints

- **CORE:** the live map of every tram (`{trams_now}` on screen); the tram jam detector; one light flag for a bus or trolleybus that has stood within 50 m for 2 hours or more, listed and not drawn (the map draws trams only), which never opens a jam and never reaches Better Stack; one small marker (dark core, ice ring) for a lone tram that has stood for 10 minutes, which is a flag and never a jam; one Better Stack incident per stop area (create, resolve, and an honest card when the call fails or runs dry; other jams around the same stop name show "part of" that incident); the Snowdrift at now, +10, +20 and +30 minutes; "Block the track here" with a 0 to 60 minute slider; the rewinder across all recorded days (day picker, one track over the whole recording in 5-minute bins with jam marks and gaps, the one-day track in 5-minute steps, play at 1x / 10x / 60x); the advent string, where every bulb picks its day in the rewinder, and the featured advent door `{demo_event}` with its stop-area headline; the counters (with "jams detected" and the median lead) and the LIVE / REPLAY badge.
- **STRETCH (built only if the 14:45 checkpoint is green; no CORE part depends on one):** the WATCH state and its map mark (S0d); the list-only sheet for browsers without WebGL2 (S0e); the desktop layout with the sheet as a fixed right column (S0f); hourly keyframes, 600x and smooth drag in the rewinder (S1); the jump from any other day's bulb to that day's worst jam (S2); Better Stack comments, reopen and status reports; the Snowdrift ladder and the model-against-observed line; desktop rails and panels; tram tails; MCP.
- Detection covers trams in full, and buses and trolleybuses with one flag. Metro is not drawn in CORE and never checked; buses and trains are not drawn.
- Christmas markets are plain decorative pins: a name and a position, nothing else.
- About 2,700 vehicles are in service at the weekday peak and about 1,800 at midday (vehicles with a fresh fix inside one minute, MEASURED Wed 2 Dec 2026). The design is sized for the peak. Only trams are drawn, about 300 to 400 at peak, on the phone, the desktop and the pitch, each sliding between fixes (CORE; tails are STRETCH, S10). The count on screen is always the computed `{trams_now}`, never a typed number.
- Dark only. Phone first. Total JS ≤ 620 KB gzip (app code ≤ 85 KB), CSS ≤ 25 KB, UI fonts ≤ 90 KB on the phone, map label glyphs ≤ 250 KB gzip loaded lazily after first paint, first view ≤ 1.2 MiB.
- Fonts must be SIL OFL, self-hosted, subset to Latin + Latin Extended-A (Czech stop names).
- No sign-up, no location access, must work inside Instagram, Facebook and Lens webviews. Without WebGL2, CORE shows one line: "This browser cannot draw the map. Open the link in Chrome or Safari." The list-only sheet is STRETCH (S0e).
- No particles except the optional snow; nothing flashes 3 times a second or more (WCAG 2.3.1): the jam pulses slowly (about 0.8 Hz) and twinkle stays under 3 Hz (twinkle is STRETCH, S10); `prefers-reduced-motion` turns twinkle and the snow off, makes the jam steady red and makes Snowdrift steps appear by hard cut.
- Terminology: **bulb** = stop, **string** = line, **jam** = a detected tram pile-up, **Snowdrift** (subtitle "blast radius" on first use) = the modelled queue behind a blocked track, **block the track** = a closure the user sets in the model, **door** = a deep link to a day's worst detected jam, **replayed detection** = what the detector would have done on a recorded day. Real, replayed and modelled are always labelled apart (LIVE / REPLAY badge, MODELLED chip, REPLAYED DETECTION).
- Screen examples use placeholders (`{demo_event}`, `{detect_latency}`, `{lead_outcome}`, `{alert_seen}`, `{alert_start}`, `{incident_id}`, `{first_ts}`, `{jams_total}`, `{median_lead_min}`, `{lead_n}`, `{area_name}`, `{area_trams}`). The values are filled on the day from the batch pass, never typed by hand. No event fact is typed anywhere: no stop name, date, time, tram count, line or duration. The start of the recording is `{first_ts}`.
- On-screen strings added by the review of 3 Dec. Counters row of the app: "{jams_total} jams detected" and "median lead {median_lead_min} min · {lead_n} of {jams_total} with an alert naming the stop" (the second is hidden when `{lead_n}` is 0; `{lead_n}` and the median cover outcomes A and B only, not outcome R).
- The app keeps the lead line on the incident card for every replay jam (a live jam has no lead yet) and the median-lead counter. Under the lead line, when an alert was matched (outcome A, B or R), the card in the app has one info line with both times: `FEED {alert_seen} · ALERT START {alert_start}`. The lead line is one of five strings; outcome R, an alert that names only a line of the jam, reads `OPEN FEED: RELATED ALERT` and shows no minutes.

## Brand Commitments

- Name: **Fairy Lines**.
- The governing picture is a string of fairy lights: a dark cable with warm bulbs. Christmas reads through static cues, never particles.
- Mission said aloud: "Untangle the lights". Other missions are labels only.
- Luma says "Pick your Christmas mission" (one) [src-1], so "Santa's control room" (the live map and the detector) and "Jingle alerts" (one incident per stop area) are on-screen labels only (final).
- Honest about limits: operator-estimated delays, no occupancy data, the queue forecast labelled MODELLED, past detections labelled REPLAYED DETECTION, and a lead only ever measured against the open feed's own timestamp of the first version with the alert.

## Evidence on Hand

- `docs/SPEC.md` section 6 (6a to 6c, 6e, 6f); the featured jam and the day rule: `contracts/detector.yaml`, `contracts/betterstack.md`. The old section 6d is deleted: design tokens live in `contracts/design/` (values) and `DESIGN.md` (rules and reasons).
- `contracts/pitch.md` (the deck contract; the deck itself is outside this repo), `contracts/placeholders.md` (the one placeholder list, lead outcomes and honesty strings), `contracts/components.md` (one spec per component), `docs/PRE-DAY.md` (data pipeline and before-the-day work), `docs/SOURCES.md` (sources and URLs).
- `DESIGN.md` in this folder; `IMPECCABLE-CRITIQUE.md`, a dated review record of 1 Dec 2026.
- Mockups in the design scratch folder are throwaway and never evidence. They are not in the repo.
- Do not invent recorded numbers; every figure on a design is illustrative until the detector or the engine produces it.

## Product Principles

*(Inferred from the spec and the owner's decisions; not yet confirmed by the owner.)*

0. **Monitoring first:** it opens and closes real incidents.
1. **Answer before map.** The jam status arrives before anything decorative does.
2. **One cause, one effect.** A tram stops, the queue grows. Nothing else competes with that moment.
3. **Never show stale, replayed or modelled numbers as live.** The label is part of the number.
4. **Built for the worst screen.** A mid-range phone in a webview, and a 360p video tile.
5. **A twin, not a map.** If a choice makes it look more like a navigation app, it is the wrong choice.
6. **Failure removes light.** A dark core with a ruby ring, never a warning colour painted on top.

## Accessibility & Inclusion

Tap targets ≥ 56 px, body ≥ 17 px, nothing hover-only, contrast computed with WCAG 2.x against the ink ground, state never carried by colour alone (vehicle states, stall points and blocked stops use shape), reduced motion honoured.
