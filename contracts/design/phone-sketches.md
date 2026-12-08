<!-- tier: CORE. STRETCH lines are marked inside each sketch. -->
# Phone sketches: the app

Tier: CORE. Each sketch carries its own label. A line marked STRETCH is built only if the 14:45 checkpoint is green, and no CORE line reads it.

Sources: `docs/SPEC.md` sections 6a, 6e and 6f, section 7.9 (phone) and section 7.12 (rewinder) of `contracts/components.md`, and `docs/design/DESIGN.md`. These are layout sketches, not pixel designs. Sizes and colours come from `tokens.css`. Every value in braces is a placeholder, filled from a real response. No sketch holds a real event, time, id, line or count. Names from the one placeholder list, `contracts/placeholders.md` section 2 (`{demo_event}`, `{trams_now}`, `{incident_id}`, `{bs_status}`, `{bs_created_at}`, `{lead_outcome}`, `{alert_seen}`, `{alert_start}`, `{t_detect}`, `{asof}`, `{code}`, `{first_ts}`, `{first_day}`, `{jams_total}`, `{median_lead_min}`, `{lead_n}`, `{bs_title}`, `{bs_error}`) mean the same here. `{first_ts}` is the start of the recording (`first_ts` of the manifest, shown in Prague time); no start time is typed by hand. `{replayed_line}`, `{card_line}`, `{dpp_line}`, `{limits_line}`, `{repo_url}` and `{mcp_url}` are sketch shorthand for fixed strings and are local to this file. Every other brace is a field of the response drawn in that sketch.

Legend:

```
( )  idle stop or unlit bulb        (*)  lit bulb
 o   vehicle, MOVING                (o)  vehicle, STANDING
(X)  dead bulb: dark core, ruby ring
 x   stuck tram: red bulb
- -  dead cable (ruby dashes)       ===  Snowdrift, solid ice blue (MODELLED)
[ ]  button or chip                 ///  recording gap (hatched)
(b)  lone-tram flag: small dark core, ice ring
```

First view (CORE): On launch the phone map frames the open jams (not CLEARED, from `/api/incidents/live`): with one or more, `fitBounds` to every open jam's stretch and its stuck trams, padded by the sheet height at the bottom, the status line height (42 px, below) plus 24 px at the top and 24 px on each side, zoomed in no further than zoom 13 (the `{demo_stop}` view) and out no further than the zoom that fits the whole tram network; with no open jam the first view is centred at zoom 13 on the stop area of `{demo_event}`, with `{demo_stop}` as the default until `{demo_event}` is confirmed at 13:45 (components 7.8).

The sheet has three heights: Peek 132 px, Half 48dvh (60dvh once a block is set or in REPLAY), Full 88dvh; never taller than the space under the status line. Tap or swipe the 56 px sheet header to change height. Rows are 56 px lines between hairlines, not cards. Nothing floats over the map except the one status line: 16 px (`--s-4`) below the top edge of the screen and one chip (`--badge-h`, 26 px) tall, so the status line height is 42 px from the top edge.

Bus flag (CORE, row 5): a bus or trolleybus that is in service and has stood within 50 m for 2 h or more is listed in `bus_stalled[]` and not drawn (the map draws trams only). It adds no row to the sheet, never opens a jam and never reaches Better Stack. A lone tram that has stood 10 min or more (`tram_flags[]`) gets the one small marker `(b)` (preset `tramFlag`), live only. Sketch 1 shows one.

STANDING `(o)` is a drawing rule on the client: between two consecutive fresh fixes of one vehicle, with a gap of 150 s or less, moved under 15 m is STANDING. A longer gap keeps the previous state. Live, a fix is fresh when its `fix_ts` in the live file is newer; replay draws no STANDING (live only).

Tier moves of 3 Dec that touch these sketches: the WATCH mark is STRETCH (S0d), so no sketch draws one. In CORE a wide desktop window shows this phone layout; the sheet as a fixed right column is STRETCH (S0f). A browser without WebGL2 gets sketch 9 in CORE; the list-only sheet is STRETCH (S0e).

---

## 1. Live, no open jam: Peek (CORE)

```
+--------------------------------------+
| LIVE · {N} s ago                     |
|                                      |
|      o      ( )------( )   o         |
|   ( )----( )    o      \             |
|        o     (o)       ( )---( )     |
|   o        ( )------( )   (b)  o     |
|                                      |
+--------------------------------------+
|               ----                   |  sheet header, 56 px
| No tram jam right now                |  status line
+--------------------------------------+
```

After 40 s without data the stamp reads "last update {N} s ago".

## 2. Live, no open jam: Half (CORE)

```
+--------------------------------------+
| LIVE · {N} s ago                     |
|     o     ( )------( )    o          |
|  ( )----( )     o     (o)            |
+--------------------------------------+
|               ----                   |
| No tram jam right now     {trams_now}|  hero number, gold
|                           trams live |
|--------------------------------------|
| Replay {demo_event}                  |  the featured door
|--------------------------------------|
|                                      |
|--------------------------------------|
| Block the track here: {preset_label} |  pinned to the bottom edge
+--------------------------------------+
```

## 3. Live, an open jam: Half (CORE)

```
+--------------------------------------+
| LIVE · {N} s ago          [MODELLED] |
|                                      |
|  o  ( )==+30==(*)=+20=(*)+10 x x (X)- - -( )
|                                      |
+--------------------------------------+
|               ----                   |
| {n_open} tram jams right now         |  status line, as in Peek below
| {stop_a} → {stop_b}       {n_queued} |  hero number, gold
|                         trams queued |
| [{line}] [{line}] · {blocked_min} min blocked · {severity} |
|--------------------------------------|
| {stop_a} → {stop_b}                  |  every other open jam, one row each
|--------------------------------------|
| Jams here since {first_day}          |  per-stop history row
| ==*=====*=========O========*======== |  one dot per recorded jam, 6 px bar
| {day}           {day}         {day}  |  under the first, selected, last dot
| jammed {n}× since {first_day}        |
|--------------------------------------|
| Snowdrift (blast radius)  [MODELLED] |
|   +10        +20        +30          |
|  {held}     {held}     {held}  trams |
|  {queue_m}  {queue_m}  {queue_m}  m  |
| OBSERVED · {n} trams stuck           |
|--------------------------------------|
| Alert sent                           |  incident card: title
| {card_line}                          |  one sentence, wraps
| Open in Better Stack                 |  link
|--------------------------------------|
| Details                          [+] |  collapsed; opened it shows:
|  BETTER STACK INCIDENT               |
|  #{incident_id} · {bs_status}        |
|  CREATED {bs_created_at}             |
|  {lead_outcome}                      |
|  FEED {alert_seen} · ALERT START {alert_start} |
|  {t_start} · {t_detect} · {n_queued} · {lines} · {severity} |
|  Sent {hh:mm:ss}                     |  create entry of messages[]
|--------------------------------------|
| Show on map                          |
|--------------------------------------|
| Block the track here: {preset_label} |  pinned to the bottom edge
+--------------------------------------+
```

- Status line with open jams: "{n_open} tram jams right now" ("1 tram jam right now" for one), the first line of the sheet in Peek and in Half. `{n_open}` is the number of open (not CLEARED) jams in `/api/incidents/live`. In Peek the worst open jam follows it (SPEC 6a); with no open jam the line is "No tram jam right now" (sketch 1).

  ```
  +--------------------------------------+
  |               ----                   |  sheet header, 56 px
  | {n_open} tram jams right now         |  status line
  | {stop_a} → {stop_b}                  |  the worst open jam
  +--------------------------------------+
  ```
- The hero is the worst open jam (highest severity). Under the hero's badge line: with two or more open jams, every other open jam is one 56 px row directly under this line, worst first (`contracts/severity.md` order); the row selects that jam, as tapping it on the map does. Tapping another jam row selects it; so does tapping a jam on the map. The selected jam has a text-colour ring on the map.
- Tap order on the map: (1) a stop bulb within 20 px blocks that stop (unchanged); (2) otherwise a stuck tram or a jammed stretch within 20 px selects that jam: ring, 700 ms `fitBounds` to the stretch, sheet to Half on that jam; (3) otherwise bare wire within 10 px blocks that cable. The jam row and "Show on map" do the same as (2). Fallback if cut at 14:45: only the jam row selects. Tapping a jammed stretch selects the jam and does not open the block sheet; tapping the stop bulb at its end still does.
- "Jams here since {first_day}", between the hero and the Snowdrift row: one dot per recorded jam of this stop area on the same 6 px bar as the rewinder, day labels under the first, the selected and the last dot, and the sub-line "jammed {n}× since {first_day}". Day labels read `D Mon` in English, for example `30 Nov`; dots sit by date, in proportion, between the first and the last day. Tapping a dot behaves like tapping a jam mark in sketch 5. Source: `history/index` marks by `area_name`. The row is hidden when the jam is the only jam recorded with that `area_name`; the replay Half sheet shows it too (sketch 6).
- On the map: the stretch between the two stop bulbs is red and pulses slowly, the stuck trams are red bulbs queued inside it, and the Snowdrift is one solid ice-blue line with the labels `+10`, `+20`, `+30`.
- `{card_line}` is sketch shorthand for the one sentence of the card's state; the exact strings are in `docs/design/DESIGN.md`, "Incident card". On an open card it follows `official.outcome` (a live jam has `official: null`: the "R, C, D, no match" sentence), and on the featured replay card it is the honesty string of `contracts/placeholders.md` section 7 followed by "This incident is a replay." Every line under "Details" is a stored field, shown as it was stored.
- Under "Details", under `{lead_outcome}`, the card has one info line, `FEED {alert_seen} · ALERT START {alert_start}`, on every card of sketches 3, 6 and 7. It is shown only when an alert was matched (outcome A, B or R). Outcome R (an alert that names a line of the jam and no stop of it) shows `OPEN FEED: RELATED ALERT` as its `{lead_outcome}` line, with the info line under it and no minutes. `{alert_seen}` is shown `HH:MM:SS` and `{alert_start}` `HH:MM`, both Prague time. When the alert has no start time the line shows only `FEED {alert_seen}` (`contracts/placeholders.md`, section 6).
- STRETCH (S6), under the Snowdrift row: the ladder "if cleared in 10 / 20 / 30 / 60 min" and the line "model {n}, observed {m}".
- STRETCH (S3): comment entries on growth. STRETCH (S8): the button "Open evidence rows".

Resolved variant (CORE): a cleared owner jam stays in the live list for 15 min after CLEARED; its card turns to "Jam cleared" at CLEARED, and the card_line below gains "Better Stack closed the incident." once `betterstack.resolved_at` is set. Same place as the incident card above.

```
|--------------------------------------|
| Jam cleared                          |  title
| {card_line}                          |  "Trams moved again at {t_clear}. Better Stack closed the incident."
| Open in Better Stack                 |  link
|--------------------------------------|
| Details                          [+] |  collapsed, as above
|--------------------------------------|
```

## 4. Closure with slider: Half 60dvh (CORE)

Opened by tapping a tram stop bulb (blocks the whole stop: every tram platform of that name, both directions), a stretch of tram cable (that one direction only), or the pinned row. The sheet opens at Half 60dvh.

```
+--------------------------------------+
| LIVE · {N} s ago          [MODELLED] |
|  o  ( )===+{m}===(*)  o  (X)- - -( ) |
+--------------------------------------+
|               ----                   |
| Block the track here                 |
| {preset_label}              {held_n} |  hero number, gold
|              trams held at +{m} min  |
| [{line}] [{line}] · {queue_m} m of queue  [MODELLED] |
|--------------------------------------|
| How long the track stays blocked     |  visible label
|  10      20     _30_     60    min   |  block length, 30 by default
|--------------------------------------|
| Time since the block began  +{m} min |  visible label
| start ======O================ +60 min|  slider, picks a frame
|--------------------------------------|
| [        Switch it back on         ] |  primary button
+--------------------------------------+
```

- On a stop bulb tap the map runs `fitBounds` to a box 0.006° wide and 0.004° high centred on the stop, with the sheet height as bottom padding, over 700 ms.
- One GET returns 61 one-minute frames. Dragging the slider costs no request.
- The map shows each blocked edge as ruby dashed dead cable and the modelled queue as one ice-blue line at the slider minute. A blocked stop: every bulb of the stop is a dead bulb. A blocked stretch: only its one dashed cable, no dead bulb. Tap order: a stop bulb within 20 px blocks that stop; otherwise a stuck tram or a jammed stretch within 20 px selects that jam (sketch 3) and does not open this sheet; otherwise bare wire within 10 px blocks that cable. Tapping the stop bulb at the end of a jammed stretch still blocks the stop.
- Once the block has ended (the slider minute is past the block length) the title reads "{name}: back on", a line says "Queue gone by +{N} min", and the button reads "Back to live map" instead of "Switch it back on".
- Vehicles stay where they are. The model draws a line and numbers, never a vehicle.
- The scenario is in the page URL.

## 5. Rewinder, all recorded days: Full (CORE)

Page URL `/?t={t}`; a door is the deep link `/?t={t}&jam={jam_id}&x=60`. In the `jam` parameter `>` is sent as `%3E` and `@` as `%40`. The same map, sheet and cards, drawn from recorded files. `t` = Prague `YYYYMMDDTHHMM` or `YYYYMMDDTHHMMSS` of a recorded moment (`20261209T134120`); with `jam`, the rewinder opens the chunk of that mark and seeks to `t` snapped to the 10 s step as `contracts/conventions.md` (Times, rule 5) says; the door sets `t` = `t_detect` of the jam. `x` is the playback speed, one of `1`, `10`, `60`, default `1`. A `t` outside the recording is ignored and the app opens LIVE. `jam` is URL-encoded as in openapi.

```
+--------------------------------------+
| REPLAY · {day} {hh:mm} · {speed}×    |
|     o     ( )------( )    o          |
|  ( )----( )     o     (o)            |
+--------------------------------------+
|               ----                   |
| Back to live                         |
|--------------------------------------|
|  (-)--(*)--(*)--( )--(*)--( )--( )-> |  ten door bulbs, 30 Nov to 9 Dec
|  {d}  {d}  {d}  {d}  {d}  {d}  {d}   |  day number under each
|--------------------------------------|
| =[X]===//===[X]=====O=======[X]===== |  whole recording since {first_ts}, 5-min bins
|--------------------------------------|
| ====[XX]======O====/////====[X]===== |  the chosen day, 5-min steps
|--------------------------------------|
| [Play]      1x     _10x_     60x     |  speeds, cap 60x
+--------------------------------------+
```

- Two tracks, both CORE (rows 12 and 13). The upper one is ONE track over the whole recording since `{first_ts}`, in 5-min bins, with jam marks and gaps, drawn from `GET /api/history/index`. The lower one is the chosen day in 5-min steps; each step loads one 5-min chunk.
- In REPLAY the Half sheet (60dvh) holds, in this order: the hero, "Jams here since", the one-day "Time of day" track and Play, and the card; its content scrolls at 60dvh (sketch 6); the whole-recording track and the doors stay in Full. The thumb stays on 5-min steps; the map redraws when the thumb lands (the smooth preview stays S1).
- The two thumbs show the same moment. Moving the thumb of the upper track to a bin loads that bin's day into the lower track and selects that day's door bulb. Tapping a door bulb moves the upper thumb into that day.

- Door bulbs: lit = the day has a door (an owner jam was detected that day); unlit glass = none; half-lit `(-)` = the partial first day; emerald = today. Tapping a bulb loads that day. The strip scrolls sideways. A door is a bulb, not a box.
- Each track: a 56 px row, a 6 px bar and a 24 px thumb `O`, under a short visible label ("Day", "Time of day"; the speed row reads "Playback speed"). No control is unlabelled. The thumb snaps to a 5-min step (lower track) or a 5-min bin (upper track).
- Jam mark `[XX]`, on both tracks: a dark block with a ruby outline, at least 6 px wide, from `t_start` to `t_clear`. Tapping it moves the thumb to `t_detect` and opens the jam (sketch 6).
- Gap `/////`, on both tracks: hatched. A gap is drawn as a gap, never bridged. Inside a gap the map shows no vehicles and the line "No recording {hh:mm}-{hh:mm} (recorder offline)". A vehicle seen before a gap is not drawn as standing through it.
- Before the first recorded moment: "Recording starts {first_ts}. Nothing earlier exists."
- At the live edge playback stops and the app returns to LIVE.
- CORE: the featured door opens `{demo_event}` with the caption "Worst detected jam of {day}, replayed from the recording". A day with no jam says "No qualifying jam recorded".
- STRETCH (S1): hourly keyframes, a fourth speed "600× · 1 frame per minute", a smooth drag preview. In CORE the map redraws when the thumb lands on a step, not while it is dragged. STRETCH (S2): tapping a lit bulb also jumps to that day's worst jam.

## 6. REPLAYED DETECTION card: Half (CORE)

A past jam opened from a jam mark or a door. In REPLAY the Half sheet (60dvh) holds, in this order: the hero, "Jams here since" (hidden when the jam is the only jam recorded with that `area_name`), the "Time of day" track and Play (sketch 5), and the card; its content scrolls at 60dvh.

```
+--------------------------------------+
| REPLAY · {day} {hh:mm} · {speed}×    |
|  o   ( )----( )   x  x  (X)- - -( )  |
+--------------------------------------+
|               ----                   |
| {stop_a} → {stop_b}       {n_queued} |
|                         trams queued |
| OBSERVED · {n} trams stuck           |
|--------------------------------------|
| Jams here since {first_day}          |  per-stop history row, as sketch 3
| ==*=====*=========O========*======== |
| {day}           {day}         {day}  |
| jammed {n}× since {first_day}        |
|--------------------------------------|
| Time of day                          |  visible label
| ====[XX]======O====/////====[X]===== |  the chosen day, 5-min steps
| [Play]      1x     _10x_     60x     |
|--------------------------------------|
| REPLAYED DETECTION                   |  label
| No alert was sent                    |  title
| {replayed_line}                      |  wraps; exact string below
|--------------------------------------|
| Details                          [+] |  collapsed; opened it shows:
|  {lead_outcome}                      |
|  FEED {alert_seen} · ALERT START {alert_start} |
|  {t_start} · {t_detect} · {n_queued} · {lines} · {severity} |
|  Would have been sent {hh:mm:ss}     |
|--------------------------------------|
| Show on map                          |
+--------------------------------------+
```

- `{replayed_line}` stands for this exact string: "Our detector would have fired at {t_detect}. No Better Stack incident existed then."
- A past jam shows its observed trams only, with no forecast line.
- The featured event `{demo_event}` is the one exception. Its ice-blue forecast line is drawn under `MODELLED · forecast as computed at {asof}`, and its card is the replay card below, under the label `REPLAYED DETECTION`. The replay card has no "Open in Better Stack" link: a replay incident has no public page.

```
| REPLAYED DETECTION                   |  label, as on every replayed jam
| Replayed jam · {event_date}          |  title
| {card_line}                          |  "Our detector would have fired ..."; wraps
|--------------------------------------|
| Details                          [+] |  collapsed; opened it shows:
|  BETTER STACK INCIDENT               |
|  #{incident_id} · {bs_status}        |
|  [REPLAY] CREATED {bs_created_at}    |
|  {lead_outcome}                      |
|  FEED {alert_seen} · ALERT START {alert_start} |
```

## 7. Dry-run card and failed card (CORE)

Same place as the incident card in sketch 3. The card never shows an id that Better Stack did not return. Every card shows its label if it has one, a title, one plain sentence (`{card_line}`) and "Open in Better Stack" when a live incident exists and `betterstack.url` is not null (`contracts/components.md` 7.9), never on a replay card (`docs/design/DESIGN.md`, "Incident card"); the stored lines sit under its collapsed "Details" row, as drawn in sketches 3, 6 and 7.

Dry run (`kind: dry_run`):

```
|--------------------------------------|
| DRY RUN                              |  label
| Nothing was sent                     |  title
| {card_line}                          |  "This is a dry run. ..."; wraps
|--------------------------------------|
| Details                          [+] |  collapsed; opened it shows:
|  DRY RUN, not sent                   |
|  {bs_title}                          |  the title that would have been sent (create entry of messages[])
|  {lead_outcome}                      |
|  FEED {alert_seen} · ALERT START {alert_start} |
|  Would have been sent {hh:mm:ss}     |
```

Failed call (`kind: failed`): the title in jam-red text; the failure line and the raw error are under "Details":

```
|--------------------------------------|
| Alert not delivered                  |  title, jam-red text
| {card_line}                          |  "We could not reach Better Stack. ..."
|--------------------------------------|
| Details                          [+] |  collapsed; opened it shows:
|  Better Stack call failed: HTTP {code}|
|  {bs_error}                          |  the raw error text (betterstack.error); in the app only
|  {lead_outcome}                      |
|  FEED {alert_seen} · ALERT START {alert_start} |
|--------------------------------------|
```

## 8. About panel: bottom of Full (CORE)

Above it in the Full state sits the counters row (CORE, row 17): snapshots, vehicle positions, days recorded since `{first_ts}`, jams detected and the median lead, all computed, from `/api/stats`.

```
|--------------------------------------|
| {snapshots} · {positions} · {days} days since {first_ts} |
| {jams_total} jams detected           |
| median lead {median_lead_min} min · {lead_n} of {jams_total} with an alert naming the stop |
|--------------------------------------|
| About                                |
| Built today by Cursor agents         |
| {dpp_line}                           |  wraps; exact string below
| {repo_url}                           |
| {limits_line}                        |  wraps; exact string below
| {mcp_url}  add it to your Cursor     |  STRETCH (S12)
+--------------------------------------+
```

- `{dpp_line}` stands for this exact string: "You twinned DPP's network. I twinned DPP's other network."
- `{limits_line}` stands for this exact string: "The queue forecast is MODELLED from the timetable and live delay. Dispatcher actions are not modelled."
- The "median lead" line is hidden when `{lead_n}` is 0. `{lead_n}` counts jams with outcome A or B only; outcome R is not in the count or the median. `{median_lead_min}` can be negative (the open feed was first) and is printed with its sign.
## 9. Browser without WebGL2 (CORE)

The map cannot be drawn. The page shows one line and nothing else.

```
+--------------------------------------+
|                                      |
| This browser cannot draw the map.    |
| Open the link in Chrome or Safari.   |
|                                      |
|                                      |
+--------------------------------------+
```

- The exact string is: "This browser cannot draw the map. Open the link in Chrome or Safari."
- STRETCH (S0e): the list-only sheet (open jams, Snowdrift numbers, the closure result and the doors as text) replaces this line.

## 10. The deck's scripted phone (DECK ONLY)

Not built in the app, and it changes nothing above: sketches 1 to 9, sketches 3 and 4 included, are what the app builds. The pitch deck (`contracts/pitch.md`) draws those screens with scripted values from its `deck-data.json`. This section only says which screen the deck shows at each keyframe and which differences the owner's 16:00 compare (`contracts/pitch.md` section 11 (i)) does not count.

| Keyframe | Sheet | What the phone shows |
|---|---|---|
| 03a | Peek | trams glide; sketch 1's status line "No tram jam right now" (owner, 6 Dec: `contracts/pitch.md` section 5.1 exception, B3 only) |
| 03b | Peek, then Half 48dvh | three jams appear; with each one the Peek status line counts them ("1 tram jam right now", "2 tram jams right now", "3 tram jams right now") above the worst jam; then sketch 3 in Half: the status line, the hero for the worst jam and one row per other open jam under its badge line |
| 04a | Half 60dvh (REPLAY) | sketch 6 order: hero, "Jams here since", Time of day and Play; the chip reads "REPLAY" only (no day or speed) while `b4.source` is `scripted` |
| 04b | Full 88dvh (REPLAY) | one swipe up: sketch 5 without its "Back to live" row: the door bulbs (the open door is the day of `history.days[selected]`), the whole-recording track ("Day"), the Time of day track, "Playback speed" with Play; values from `b4.recording` |
| 04c | Full, then Half 60dvh (REPLAY) | both thumbs glide back to `scrub_time`; at release one swipe down to Half (as 04a), the jam turns red and the trams slide together |
| 05a, 05b, 05c | Half 48dvh | sketch 3 hero and the open card: "Alert sent", then "Jam cleared" |
| 06a | Peek | the tapped stop bulb with the selection ring |
| 06b, 06c | Half 60dvh (block set) | sketch 4 with the queue at +10, then +20 and +30 |
| 07 | Peek | the calm map, frozen and dimmed by the stage |

- Sketch 4 in the deck: `{preset_label}` is the stop name (in the app: the `label` of `/api/presets`), the line badges are every tram line at the stop, and the block length is 30 min.
- A clip slot shows the same screen recorded in the real app, held to `contracts/pitch.md` section 5 (rule 10: no LIVE badge, no "right now").

Deliberate differences the 16:00 compare must not count as defects:
- the scripted phone has no `LIVE` stamp and no tram count; the sheet's status line appears only in B3 (03a, 03b), and 05 shows no count line above its hero;
- the B4 Full sheet has no "Back to live" row (`contracts/pitch.md` section 5.1);
- the REPLAY chip has no day or speed;
- B3 shows no card (it is below the fold at 48dvh);
- the scripted map holds 30 to 45 trams while the app draws its full peak;
- B5 numbers are scripted;
- the deck cuts to a camera's end frame where the app runs its 700 ms `fitBounds`; the end frame is the same.
