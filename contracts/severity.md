Tier: CORE

# Severity: the one definition

Source: sections 7.4 and 7.5 of `contracts/components.md`. Every part of the app that needs a severity reads this file. There is no second formula.

## Levels

The level comes from the queue, not from time. Check critical first, then major, then minor.

| Level | Rule |
|---|---|
| critical | 5 or more queued, or 3 or more lines |
| major | 2 to 4 queued |
| minor | 1 queued |

- `n_queued` = trams standing behind the head tram at that tick (signal E2 of `detector.yaml`).
- `lines` = the distinct lines of the head tram and the trams queued at that tick. So `lines` can never be more than `1 + n_queued`.
- The level is computed on every tick from the current values.
- The stored `severity.level` is the highest level the jam has reached. It never drops, also when the queue shrinks.
- A jam opens with 1 or more queued (`detector.yaml`, `states.INCIDENT`), so every jam has a level. A lone tram is not a jam and has no level.
- 3 lines need at least 2 queued. So the "3 or more lines" clause lifts a major jam to critical. It never lifts a minor one.
- The thresholds (1, 2 to 4, 5 queued; 3 lines) are design choices. They are UNMEASURED.

## Score (ranking only)

`score = (1 + n_queued) x blocked_min`

- The head is the `1`.
- `blocked_min` = minutes since the head's stall began (`t_start`), capped at 60 (for the score only; screens show the uncapped whole minutes).
- Only observed quantities go in. Nothing modelled, nothing from the timetable.
- The highest score possible with the cap is `(1 + n_queued) x 60`.
- The score sets no level. It only ranks jams of the same level: the featured jam, the doors and the hero order.

## The one order

Highest level, then highest score, then earliest `t_start`.

This is the sort rule for every list of jams: `severity` (the level word, ranked critical, then major, then minor; never alphabetical) descending, then `severity_score` descending, then `t_start` ascending. It sorts `jams[]` of `/api/incidents/live`, `jams[]` and the `door` of `/api/anomalies/{day}`, the doors of `/api/history/index`, and `GET /admin/demo-candidates` (`contracts/openapi.yaml` refers here). In the per-jam file the score is `severity.score`.

Worked examples (synthetic, not events):

| n_queued | lines | level | blocked_min | score |
|---|---|---|---|---|
| 1 | 2 | minor | 4 | 8 |
| 1 | 2 | minor | 45 | 90 |
| 2 | 2 | major | 4 | 12 |
| 4 | 2 | major | 10 | 50 |
| 2 | 3 | critical (3 lines) | 4 | 12 |
| 5 | 2 | critical (5 queued) | 4 | 24 |
| 9 | 4 | critical | 90 | 600 (blocked_min counted as 60) |

Row 2 shows that time alone never lifts a level: 1 queued stays minor after 45 min.

## Where it is used

| Use | Rule |
|---|---|
| Better Stack floor | `BETTERSTACK_MIN_SEVERITY`, default `major`. So Better Stack opens only when 3 or more trams stand (the head plus 2 queued). The floor is checked on every tick while the jam is open, so a jam that starts `minor` can become an owner once it grows. The floor is always `major`, live and in the batch pass; no rule changes it on the day. See `betterstack.md`. |
| One incident per stop area | A jam at or above the floor becomes an owner, and one incident is created for it, unless it shares a stop name with an owner whose incident is open: an owner that is not yet CLEARED, or was CLEARED 600 s ago or less (`part_of_window_s`). Then it gets `part_of` = that owner's `jam_id` and sends nothing. A jam below the floor that shares a stop name with such an owner gets `part_of` too. Full rule: `part_of` in `detector.yaml`. |
| Better Stack metadata | The level word goes into the `Severity` metadata key. |
| Advent doors | Candidates are owner jams only: `part_of` is null and the level is at or above the floor. The door of a day is that day's worst REAL detected owner jam, in the one order. A day with no owner jam has no door. |
| Demo candidates and the featured jam | `derived/demo_candidates.json` has the same candidates and the same order as the doors, over the whole recording. Its first row is the featured jam `{demo_event}`, so it is also the door of its day, until the owner names another (`featured_rule` in `detector.yaml`). So `{demo_event}` always owns its incident, and the replay post creates exactly that incident. |
| Day rule for Better Stack | Counted by the batch pass on the busiest fully recorded day: `{jams_per_day_max}` = owner jams (creates) with floor `major`. At milestone M3, 13:45: if `jams_per_day_max` is 12 or fewer, `BETTERSTACK_AUTOPOST=true`. Else autopost stays off for the day. The floor stays `major` either way. The limit of 12 is a design choice, UNMEASURED. The flag rides on the next planned deploy after 13:45. If 3 creates land in the first 30 minutes after autopost is on, the owner pauses by hand (`POST /admin/betterstack/pause`). Dry run is not part of this rule. See `betterstack.md` section 8.1. |
| Hero in the app | The worst open jam, in the one order, is the one hero. |
| Stored fields | Per-jam file: `severity: {score, level}`, with `level` the highest level reached. Anomalies table: `severity_score`, `severity`. |

## Map and card styling (names from `docs/SPEC.md` section 6)

Section 6 gives no colour, size or mark per level. A jam looks the same on the map whether it is minor, major or critical. The level shows in three places only.

| Place | Tier | minor | major | critical |
|---|---|---|---|---|
| Hero line in the app (lines badges, `{blocked_min}` min blocked, the severity word) | CORE | word "minor" | word "major" | word "critical" |
| Incident card (`docs/SPEC.md` section 6f), line of detector facts under the card | CORE | word "minor" | word "major" | word "critical" |
| Network lamp, top strip | STRETCH (S9) | amber, word "watch" | dark core with a ruby ring, word "jam" | dark core with a ruby ring, word "jam" |

The network lamp also shows amber "watch" for a WATCH with no jam, and emerald "clear" when no jam is open. WATCH itself is STRETCH (S0d); in CORE `watch[]` is always empty.

The same for every level (CORE):

| Thing | Map preset or token |
|---|---|
| The jam stretch | `jamWire`, `jamGlow` (`--jam`, pulsing slowly on `--jam-pulse`); its bulbs `jamBulb`, `jamHalo` |
| Stuck tram in a detected jam | `vehicleStalled`, `vehicleStalledHalo` (red bulb: core `--jam-hot`, ring and halo `--jam`) |
| Blocked stop (a stop-area closure) | `deadBulb` (the head tram of a jam is a stuck tram, the row above; a dead-bulb stall point is DECK ONLY, `contracts/design/bulb-sprite.md`) |
| Blocked edge | `cableSeveredUnder`, `cableSevered` (ruby dashes) |
| Selected jam | `selectRing` (`--select`) |
| Snowdrift line | `snowdrift` (`--forecast`, ice blue, solid), MODELLED |
| Hero number `{n_queued}` | `--gold`, `--font-num` (the UI face at 800), `--fs-hero` |

Severity never changes the Snowdrift line. Gold never appears on the map.

## Choices made here (the spec does not state them)

1. `blocked_min` is counted from `t_start` in seconds and divided by 60, not rounded, for the score. The score itself is a number rounded to 1 decimal, half-up, when it is stored or served (`severity_score`, `severity.score`), e.g. `8.5`. Screens show whole minutes, rounded down.
2. `lines` counts the lines of the trams seen standing (head plus queued), not every line scheduled on the edge.
3. The door tie rule (level, then score, then earliest `t_start`).
4. The level word on a screen is the stored level, the highest reached.

## Open points for the owner

- "3 or more lines" is counted from the trams seen standing. It lifts a jam with 2, 3 or 4 queued to critical when they are on 3 or more lines. If `lines` should mean every line scheduled on the edge, the clause would fire far more often, and the level would no longer come from observed quantities only.
- An open jam whose queue has dropped to 0 keeps its stored level until it is CLEARED.