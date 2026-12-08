Tier: CORE (parts marked STRETCH are built only if the 14:45 checkpoint is green)

# Better Stack contract

Source: `contracts/components.md` section 7.5, `docs/SPEC.md` section 4, decisions sheet v4 section 7, the owner's review rounds of 3 Dec 2026 (D1, D7; round 2: V1, V2, V3, V5), research note 3. Tier rows are in `docs/SPEC.md` section 7; STRETCH detail is in `docs/STRETCH.md`. Descriptions and templates only, no code. Every `{...}` is a placeholder. No id, time or count in this file is real.

Placeholder names: `{demo_event}`, `{event_date}`, `{t_detect}`, `{incident_id}`, `{bs_status}`, `{bs_created_at}` and `{code}` are names of the one placeholder list (`contracts/placeholders.md`, section 2) and mean the same here. `{jam_id}` is the field of that name. Every other name in braces (`{title_prefix}`, `{from_name}`, `{lines_csv}`, `{held_10}` and the like) is a template slot local to this file, filled by the writer from the per-jam file.

## 1. What it does

| Part | Tier |
|---|---|
| Create one incident per stop area: one for each owner jam (section 5.1). An owner is a tram jam at or above the severity floor that shares no stop name with an owner whose incident is open (section 5.1) | CORE |
| Attach every other jam that shares a stop name with an owner whose incident is open to that owner's incident (`part_of`). An attached jam makes no call | CORE |
| Resolve the incident 600 s after the owner is CLEARED (`part_of_window_s`), even if an attached jam is still open. An owner that stalls again inside those 600 s keeps the same incident (section 5.1) | CORE |
| Guards (one breaker rule), dry run, the honest failure card | CORE |
| Comments on real growth, reopen, status reports | STRETCH (S3) |
| Heartbeat ping | STRETCH (S4) |

One owner jam (`jam_id`) gets at most one incident, and a jam with `part_of` set gets none of its own. A lone standing tram is never a jam (it is only a flag in `tram_flags[]`), so it never gets an incident. The detector never calls Better Stack. It puts events on an in-process queue. One writer task (`monitor/incidents/`) owns every call, the state file and the guards, so a slow call never delays a poll.

## 2. API facts

Source for every row: the official OpenAPI file `https://betterstack.com/openapi/latest/incidents.json` (read 3 Dec 2026), plus the page named in the row. Tag: SOURCED.

| Fact | Value | Page |
|---|---|---|
| Host | `https://incidents.betterstack.com` | `https://betterstack.com/docs/uptime/api/getting-started-with-uptime-api/` |
| Auth | header `Authorization: Bearer {BETTERSTACK_TOKEN}`, plus `Content-Type: application/json` | same |
| Team | add `?team_id={BETTERSTACK_TEAM_ID}` only when the token reaches more than one team; without it such a token gets 422 | same |
| Create | `POST /api/v6/incidents`. Success 201. `data.id` is a string. `attributes.status` starts as `Started` | `https://betterstack.com/docs/uptime/api/create-a-new-incident/` |
| Create fields | `summary` (comes back as `cause`), `name`, `description` (posted as the first comment), `requester_email`, `call`, `sms`, `email`, `push`, `critical_alert`, `metadata` | same |
| Resolve | `POST /api/v6/incidents/{incident_id}/resolve`. Success 200, `status` = `Resolved`. Optional body `resolved_by` (free text) | `https://betterstack.com/docs/uptime/api/resolve-an-ongoing-incident/` |
| Resolve, 409 | "The incident is already resolved, or it isn't confirmed yet." Read the body before treating it as done | same |
| Lookup | `GET /api/v6/incidents?resolved=false&metadata[Jam]={jam_id}`. Success 200, `data[]` | OpenAPI file |
| Delete | `DELETE /api/v6/incidents/{incident_id}`. Success 204. Used for test clean-up | OpenAPI file |
| Status values | `Started`, `Acknowledged`, `Resolved`, `Validating`, `Unconfirmed` | OpenAPI file |
| Error body | `{errors, required_attributes?, invalid_attributes?, allowed_values?, unauthorized_attributes?}`. `unauthorized_attributes`, or a 403 whose text says "plan", means a plan limit | OpenAPI file |
| No link | The response has no link to the incident. The card shows `data.id`, the status and the times. The writer stores `betterstack.url` in the per-jam file, built from `BETTERSTACK_INCIDENT_URL` (section 11) by replacing `{incident_id}`, e.g. `https://uptime.betterstack.com/team/0000/incidents/{incident_id}`; `url` is null when the variable is empty or the jam is a replay. The "Open in Better Stack" button needs a login, so for a visitor it is a wall: it is shown only when `url` is not null and `mode` is `live` | OpenAPI file (no link); the template is a decision of 6 Dec 2026 |
| Rate limit | None is documented for this API. The writer makes at most 1 call per 2 s (UNMEASURED, a safe guess) | OpenAPI file |
| STRETCH: comment | `POST /api/v6/incidents/{incident_id}/comments`, body field `content`. Success 201 | OpenAPI file |
| STRETCH: reopen | `POST /api/v6/incidents/{incident_id}/reopen`, within 24 hours of resolution. Success 200 | OpenAPI file |
| STRETCH: status report | `POST /api/v2/status-pages/{BETTERSTACK_STATUS_PAGE_ID}/status-reports`. Needs `title`, `message` and at least one `affected_resources` entry. `notify_subscribers` defaults to true, so always send false | `https://betterstack.com/docs/uptime/api/create-a-new-status-page-report/` |
| STRETCH: status update | `POST /api/v2/status-pages/{BETTERSTACK_STATUS_PAGE_ID}/status-reports/{report_id}/status-updates`. Needs `message` and the full list of `affected_resources` | `https://betterstack.com/docs/uptime/api/create-a-new-status-update/` |
| STRETCH: heartbeat | A plain request to the full URL in `BETTERSTACK_HEARTBEAT_URL`. Store the URL as given; never build it | `https://betterstack.com/docs/uptime/cron-and-heartbeat-monitor/` |

## 3. Free-plan results (MEASURED, the owner's tests of 3 Dec 2026)

- PASS on the free plan: create, comment, resolve an incident by API.
- PASS: 30 status-page tiles (public, no rate limit hit).
- PASS: a status report with `notify_subscribers:false`.
- Subscriptions return 403 (not available: fine, we never use them).
- `requester_email` is required (422 without).
- The incident shows the name "API request" unless `name` is set, and `summary` comes back as `cause`: **always send `name`**.
- Incoming webhook: 403 on the free plan (owner, 4 Dec 2026).

## 4. Payload templates

Placeholders only. No example in this file carries a real stop name, date, time or count; every such value is filled at run time from the per-jam file. `{title_prefix}` is empty for a live jam, `[REPLAY {event_date}] ` for the one replay post (section 9) and `[TEST] ` in a rehearsal (section 10). It goes in both `name` and `summary`, because `name` is the title a person sees.

### 4.1 Create (CORE)

`POST /api/v6/incidents`

```json
{
  "name": "{title_prefix}Tram jam: {from_name} to {to_name}",
  "summary": "{title_prefix}Trams stalled {from_name} to {to_name}: {n_queued} queued, lines {lines_csv}",
  "description": "Detected {t_detect_local}. Head tram stalled since {t_start_local}. Signals: {signals_csv}. Queued behind: {n_queued}. Lines: {lines_csv}. Severity: {severity}. Snowdrift (MODELLED): +10 min {held_10} held, +20 min {held_20}, +30 min {held_30}. Hackathon demo, not an official notice.",
  "requester_email": "{BETTERSTACK_REQUESTER_EMAIL}",
  "call": false,
  "sms": false,
  "push": false,
  "critical_alert": false,
  "email": false,
  "metadata": {
    "Jam": ["{jam_id}"],
    "Mode": ["{mode}"],
    "Severity": ["{severity}"],
    "Lines": ["{line_1}", "{line_2}"],
    "Edge": ["{from_name} to {to_name}"],
    "Source": ["fairylines-detector"]
  }
}
```

- `name` and `requester_email` are always sent.
- `call`, `sms`, `push` and `critical_alert` are hard-coded false. No env var can change them. `email` is sent false as well, as in the test of 3 Dec.
- `{mode}` is `live` or `replay`, nothing else.
- For `mode: replay` the `description` starts with "REPLAY of a recorded jam from {event_date}. Posted on {created_local} for the hackathon demo. Not live." and the rest follows.
- `Jam` and `Mode` are required metadata keys. `Severity`, `Lines`, `Edge` and `Source` are extra keys from research note 3.
- Never send `escalation_policy_id`.
- The same text is stored in `messages[]` of the per-jam file, with `sent` true or false.
- The create waits for the jam's forecast: it is sent when `forecasts[]` of the per-jam file is non-empty or 10 s after the owner check, whichever comes first. With no forecast the sentence "Snowdrift (MODELLED): …" is left out of `description` and of `messages[]`. Example: forecast ready after 3 s, so the create goes out at 3 s with the sentence.

### 4.2 Resolve (CORE)

`POST /api/v6/incidents/{incident_id}/resolve`

```json
{ "resolved_by": "Fairy Lines detector" }
```

### 4.3 Lookup (CORE)

`GET /api/v6/incidents?resolved=false&metadata[Jam]={jam_id}` with no body.

### 4.4 Comment on growth (STRETCH, S3)

`POST /api/v6/incidents/{incident_id}/comments`

```json
{ "content": "+{elapsed_min} min: {n_queued} trams queued, lines {lines_csv}. Snowdrift +10 min (MODELLED): {held_10} held." }
```

At least 60 s apart, at most 10 per incident, only when `n_queued` or the lines really changed.

### 4.5 Status report (STRETCH, S3, off unless `BETTERSTACK_STATUS_REPORTS` is true)

`POST /api/v2/status-pages/{BETTERSTACK_STATUS_PAGE_ID}/status-reports`

```json
{
  "title": "{title_prefix}Tram delays near {from_name}",
  "message": "Trams on lines {lines_csv} are held near {from_name}. This page is a hackathon demo, not an official PID or DPP notice.",
  "report_type": "manual",
  "notify_subscribers": false,
  "affected_resources": [
    {"status_page_resource_id": "{BETTERSTACK_TRAM_RESOURCE_ID}", "status": "{degraded|downtime|resolved}"}
  ]
}
```

One neutral tile, "Tram network (demo)", with the disclaimer. Per-line tiles are a further option only. `notify_subscribers` is always sent, always false.

No status report is ever posted for `mode: replay`; the 4.5 text is present tense and would lie.

## 5. Lifecycle

| Detector event | CORE action | STRETCH action (S3) |
|---|---|---|
| `incident` (tram jam) | owner check (section 5.1); the jam is an owner: guards, then create | also a status report, if on |
| `incident` with `reopened: true` | no new create: the jam keeps its `jam_id` and stays the owner of its open incident (`contracts/detector.yaml`, test vector V09) | nothing |
| every tick while the jam is open, has `part_of` null and has no state entry or a `suppressed` one (section 7, step 3) | owner check again; the jam is an owner: guards, then create | also a status report, if on |
| any event of a jam with `part_of` set | nothing: no create, no comment, no resolve of its own | nothing |
| `growing` | nothing more than the tick row above | one comment, if the limits allow (owner only) |
| `clearing` | nothing | nothing |
| `cleared` of an owner | nothing yet: the 600 s window starts at the event's `ts` (section 5.1) | nothing |
| the first poll whose `snapshot_ts` is at or after the owner's CLEARED `ts` + 600 s, with no restart of the owner in between | resolve the incident, even if an attached jam is still open | also a status update with every resource `resolved` |
| a stall on the owner's `jam_key` within 600 s of its CLEARED | no call: the jam reopens and stays the owner of the same incident, which is still open. No new create. The pending resolve is dropped. The window starts again at the next CLEARED (section 5.1) | nothing: the incident is still open. The S3 reopen is for an incident that was already resolved |
| a stall on the owner's `jam_key` after the window has run out | a new jam; at or above the floor a new owner: guards, then a new create | reopen the old incident in place of a duplicate |
| WATCH, any bus flag, any lone-tram flag (`tram_flags[]`) | never reaches the writer | never reaches the writer |

**The severity floor (the rule).** The floor is checked when the jam reaches INCIDENT and again on every tick while the jam is open, has `part_of` null and has no state entry or a `suppressed` one (section 7, step 3). So a jam that starts `minor` and shares no stop name with an owner becomes an owner once it grows. A tick is one poll. A jam that never reaches the floor and is never attached is shown in the app only. Once an owner has a state entry in any state, nothing is created for it again: one owner, one incident.

The level comes from the queue, not from time (`severity.md`): `minor` is 1 queued, `major` is 2 to 4 queued, `critical` is 5 or more queued, or 3 or more lines. So with the floor `major` an incident opens only when 3 or more trams stand: the head and 2 queued. A jam needs a stalled head and at least 1 tram queued behind it. A lone standing tram is never a jam and its flag never reaches the writer.

The floor is `major`, live and in the batch pass, always. Nothing moves it on the day.

The writer is driven by the `incident` and `cleared` transitions of tram jams. For an open jam with `part_of` null and no state entry or a `suppressed` one it also reads, on every tick, whether the jam is an owner. For an owner that is CLEARED it also checks, on every tick, whether the 600 s window has run out. If the owner reopens inside the window, that check stops until its next CLEARED.

### 5.1 One incident per stop area (CORE)

The stop names of a jam are the `from_name` and `to_name` of its `jam_key`. The detector's shared step function decides who owns and who is attached, so the result is the same live and in the batch pass (`contracts/detector.yaml`). The writer only reads it.

**The window.** An owner's incident is open from the owner's fire until 600 s after the owner's CLEARED event (`part_of_window_s: 600` in `contracts/detector.yaml`; a design choice, UNMEASURED). Both times are the detector's event `ts`, never a Better Stack state. So `step` gives the same `part_of` live and in the batch pass.

On every tick, for each open jam with `part_of` null that does not own an incident:

1. If it shares a stop name with an owner whose incident is open (the owner is not yet CLEARED, or was CLEARED 600 s ago or less), its `part_of` is set to that owner's `jam_id`. Nothing is sent. This applies at every level, also `minor`.
2. Else, if its level is at or above the floor (`BETTERSTACK_MIN_SEVERITY`), it becomes an owner. The writer creates one incident for it.

- `part_of` is the `jam_id` of the owner, or null. Once set it never changes.
- Tie in one tick: the candidates are handled in the severity order (level, then score, then `jam_key` ascending). The first becomes the owner. The others get `part_of`.
- No chaining: only the owner's two stop names count. The names of jams attached to it do not.
- A jam with `part_of` set never creates, comments on or resolves anything in Better Stack. It has no entry in the state file.
- Resolve: the incident is resolved 600 s after the owner is CLEARED: on the first poll whose `snapshot_ts` is at or after the CLEARED `ts` + 600 s. This holds even if an attached jam is still open, and also when nothing is attached. A `mode: replay` entry is ignored by this tick resolve rule: the replay post resolves its incident at once (section 9).
- An owner that restarts inside its window: if a stall fires again on the owner's `jam_key` within 600 s of its CLEARED `ts`, the jam reopens (the cooldown rule of `contracts/detector.yaml`) and stays the owner of the same incident. No new create. The pending resolve is dropped. The window starts again at the next CLEARED. Jams attached before stay attached. This is CORE and needs no Better Stack call, because the incident is still open. The STRETCH reopen (S3) is another thing: it reopens an incident that was already resolved.
- An attached jam that is still open then keeps its `part_of` (it never changes) and its card line `part of #{incident_id}`. It never creates an incident of its own, also later.
- After the window has run out the incident is resolved. A new jam on the same stop name then finds no open incident. A later stall on the owner's own `jam_key` is a new jam too. At or above the floor it becomes a new owner: a new create.
- The breaker counts creates only (section 8.2). An attached jam is no create.

Test vector 1, the 8-jam vector (SYNTHETIC; every name, time and count is made up for the test). Eight jams, J1 to J8, on eight different `jam_key`s. Each has the stop name `SYN_A_NAME` as its `from_name` or its `to_name`. Each reaches INCIDENT on a different tick, all inside 30 min, so the mass-event guard plays no part. J1 stays open the whole time. The floor is `major`.

| Tick (min after J1) | Jam | Stop names | Queued, level | Result |
|---|---|---|---|---|
| 0 | J1 | `SYN_A_NAME` → `SYN_B_NAME` | 2, `major` | owner: 1 create |
| 3 | J2 | `SYN_C_NAME` → `SYN_A_NAME` | 1, `minor` | `part_of` = J1 |
| 6 | J3 | `SYN_A_NAME` → `SYN_D_NAME` | 2, `major` | `part_of` = J1 |
| 10 | J4 | `SYN_E_NAME` → `SYN_A_NAME` | 1, `minor` | `part_of` = J1 |
| 14 | J5 | `SYN_A_NAME` → `SYN_F_NAME` | 5, `critical` | `part_of` = J1 |
| 18 | J6 | `SYN_G_NAME` → `SYN_A_NAME` | 3, `major` | `part_of` = J1 |
| 23 | J7 | `SYN_A_NAME` → `SYN_H_NAME` | 1, `minor` | `part_of` = J1 |
| 28 | J8 | `SYN_I_NAME` → `SYN_A_NAME` | 2, `major` | `part_of` = J1 |

Expected: 1 create, 7 jams with `part_of`, breaker count 1 of 6, so the breaker does not trip. The state file has one entry, keyed by the `jam_id` of J1. No resolve is sent while J1 is open. 600 s after J1 is CLEARED, 1 resolve is sent, also if some of J2 to J8 are still open.

Test vector 2, the window vector (SYNTHETIC; every name, time and count is made up for the test; the same vector is V15 in `contracts/detector.yaml`). Three jams on three different `jam_key`s. Each has the stop name `SYN_A_NAME`. The floor is `major`. C is the `ts` of the CLEARED event of O.

| Time | Jam | Stop names | Queued, level | Result |
|---|---|---|---|---|
| before C | O | `SYN_A_NAME` → `SYN_B_NAME` | 2, `major` | owner: 1 create |
| C | O | | | O is CLEARED. Nothing is sent. The window runs to C + 600 s |
| C + 540 s | A | `SYN_A_NAME` → `SYN_D_NAME` | 2, `major` | `part_of` = O, no create |
| C + 600 s | O | | | 1 resolve is sent. A is still open |
| C + 660 s | B | `SYN_E_NAME` → `SYN_A_NAME` | 2, `major` | owner: a second create |

Expected: 2 creates, 1 jam with `part_of`, breaker count 2 of 6. The state file has two entries, keyed by the `jam_id` of O and of B. A keeps `part_of` = O and its card line `part of #{incident_id}` after the resolve. A creates nothing, also later, also when it grows. B does not attach to O (the window is over) and does not attach to A (A is no owner).

Test vector 3, the owner-restart vector (SYNTHETIC; every name, time and count is made up for the test; the same vector is V16 in `contracts/detector.yaml`). One jam, O, the owner. The floor is `major`. C is the `ts` of its first CLEARED event and C2 the `ts` of its second.

| Time | Result |
|---|---|
| before C | O is an owner: 1 create |
| C | O is CLEARED. Nothing is sent. The window runs to C + 600 s |
| C + 300 s (in V16: C + 300 to 360 s) | O stalls again on the same `jam_key`. The jam reopens. Same owner, same incident. No create, no call |
| C + 600 s | No resolve. The restart dropped it, and O is open |
| C2 | O is CLEARED again. Nothing is sent. The window runs to C2 + 600 s |
| C2 + 600 s | 1 resolve is sent |

Expected: 1 create, 0 new creates after the restart, 1 resolve at C2 + 600 s, breaker count 1 of 6. The state file has one entry, keyed by the `jam_id` of O, which never changes.

Results of a resolve call:

| Result | Action |
|---|---|
| 200 | state `resolved` |
| 409, body says already resolved | treat as done, state `resolved` |
| 409, other text | retry after 30 s, up to 3 times (UNMEASURED choice) |
| 404 | the incident was deleted by hand: state `failed`, stop writing for this jam |

## 6. State file

`derived/incidents.json` under `DATA_DIR`, keyed by `jam_id`, written with a temp file and an atomic rename. One process owns it.

```json
{
  "{jam_id}": {
    "state": "pending|open|resolved|failed|dry_run|suppressed",
    "mode": "live|replay",
    "incident_id": "{id} or null",
    "created_at": "{ts} or null",
    "resolved_at": "{ts} or null",
    "responses": [
      {"at": "{ts}", "call": "create|resolve", "http": "{code}", "body": "{raw response body}"}
    ],
    "last_error": "{raw text} or null",
    "reason": "startup_grace or null"
  }
}
```

`reason` is the guard that refused the create while the entry is `suppressed` (e.g. `"startup_grace"`), and null in every other state.

In the real file `http` is a number, `body` is the JSON object Better Stack returned, and `incident_id`, `created_at`, `resolved_at` and `last_error` are a string or null.

| `state` | Meaning | `kind` in the per-jam file |
|---|---|---|
| `pending` | written before the create call; no answer yet | unchanged |
| `open` | create answered 201; `incident_id` is the id Better Stack returned | `betterstack` |
| `resolved` | resolve answered 200, or 409 already resolved | `betterstack` |
| `failed` | a call failed for good; `last_error` holds the raw text | `failed` |
| `dry_run` | `BETTERSTACK_DRY_RUN` was true; the payload was built and nothing was sent | `dry_run` |
| `suppressed` | a guard refused the create (max open, the create breaker, pause, stale data, startup grace, feed health); not final, re-tried every tick while the owner jam is open (section 7, step 3); `reason` names the guard | `null`; no Better Stack card is shown (`contracts/schemas/incident.json`) |

Only an owner jam has an entry. A jam with `part_of` set has none; its card reads the owner's entry (section 12).

`responses[]` keeps the raw answers. They are the evidence for the card.

## 7. Idempotency

The writer's state file (`DATA_DIR/derived/incidents.json`, section 6) and `derived/detector_state.json` (`state_persistence` in `contracts/detector.yaml`) are loaded together at boot; the owner of both is 7.4/7.5 (`monitor/`).

1. `BETTERSTACK_AUTOPOST` false: no automatic post is queued and no entry is written. (Only the admin replay post of section 9 skips this step.)
2. Not a tram jam: no entry. `part_of` set: no entry, ever, also when the jam grows. Not an owner (section 5.1): no entry, and the owner check runs again on every tick while the jam is open and has `part_of` null. A jam that never becomes an owner and is never attached stays in the app only.
3. Read the entry for the owner's `jam_id`. If it exists in state `pending`, `open`, `resolved`, `failed` or `dry_run`, do nothing more: one owner, one incident. A `suppressed` entry is not final: on every tick while the owner jam is open it is re-run through step 4, and when every guard passes it is replaced by `pending` and the create goes ahead. Store the reason in the entry, e.g. `"reason": "startup_grace"`. For the admin replay post only (section 9), which is idempotent: an existing entry in state `suppressed`, `failed` or `dry_run` is replaced; an entry with `mode: replay`, state `open` and an `incident_id` gets only the resolve call (answer 200, same body shape); `pending` or `resolved` blocks it, and so does `open` with mode `live` (answer 409 with the existing id; `contracts/openapi.yaml`, `POST /admin/incident/{jam_id}`). A resolve-only retry is not a create, so it does not count in the breaker window (section 8.2).
4. Run the other guards of section 8 (max open, breaker, pause, stale data, startup grace, feed health). If one refuses, write `suppressed` and stop. The mass-event check is not a writer guard: only the detector runs it (`contracts/detector.yaml` `mass_event_guard`), and those jams never open, so the writer never sees them.
5. If dry run is on, write `dry_run` with the payload and stop. No HTTP call.
6. Write `pending`. Only then send the create call.
7. On 201, write `open` with `incident_id`, `created_at` and the raw answer.
8. On a timeout, or after a restart that finds a `pending` entry: first run the lookup of 4.3. If it finds an incident, adopt its id and write `open`. If not, create.
9. At boot, sweep for orphans among the incidents the lookup shows as open that carry our `Jam` metadata. Which of them is an orphan, and its resolve, is `contracts/detector.yaml` `orphan_sweep`. A `mode: replay` entry is ignored by the boot sweep.
10. The batch pass never rewrites a jam that has an entry in this file.

Ten repeated `incident` events of one owner, with a restart between them, must give one create.

## 8. Guards (all CORE)

| Guard | Rule | Default |
|---|---|---|
| Master switch | `BETTERSTACK_AUTOPOST` must be true for any automatic post of a live jam. Set true only by the owner's decision at milestone M3, 13:45 (section 8.1) | `false` |
| Dry run | `BETTERSTACK_DRY_RUN` true = build the payload, send nothing, card says "DRY RUN, not sent". Set false with the 13:00 deploy (section 8.1) | `true` |
| Trams only | only tram jams reach the writer; no bus rule and no lone-tram flag ever does | fixed |
| Severity floor | a jam becomes an owner only at or above `BETTERSTACK_MIN_SEVERITY`; checked when the jam reaches INCIDENT and on every tick while it is open, has `part_of` null and has no state entry or a `suppressed` one. `major` means 3 or more trams standing (the head and 2 queued). The floor is always `major`; no rule changes it | `major` |
| One incident per stop area | a jam that shares a stop name with an owner whose incident is open (until 600 s after the owner is CLEARED) gets `part_of` and no incident of its own (section 5.1) | fixed |
| Max open | at most `BETTERSTACK_MAX_OPEN` incidents open at once; it counts the state entries in `open` and `pending`, live mode only (a `mode: replay` entry never counts), e.g. 2 `open` + 1 `pending` = 3 refuses the next create | `3` |
| Create breaker | ONE rule: 6 creates in any 60 min trips the breaker. It counts creates only. It stays tripped until `POST /admin/betterstack/resume`. While tripped, no create is sent. Resolves still go out | 6 in 60 min (design choice, UNMEASURED) |
| Paging off | `call`, `sms`, `push`, `critical_alert` hard-coded false | fixed |
| Subscribers off | `notify_subscribers` always false | fixed |
| Stale data | no create when the newest poll is older than 60 s | 60 s |
| Startup grace | no create in the first 120 s after boot | 120 s |
| Feed health | while the feed is unhealthy nothing opens and nothing resolves | fixed |
| Admin pause | `POST /admin/betterstack/pause` and `POST /admin/betterstack/resume`, bearer `ADMIN_TOKEN`; the flag lives in memory and in `DATA_DIR/betterstack.paused`, so a restart keeps it. `resume` also clears a tripped create breaker | resumed |
| Nothing public | no public route, no MCP tool and no visitor action can trigger a write; the token never reaches a browser | fixed |

STRETCH limits (S3): comments at least 60 s apart, at most 10 per incident; reopen within 600 s; status reports off by default.

### 8.1 The day rule (CORE)

- `BETTERSTACK_DRY_RUN=false` is set with the 13:00 deploy. It is not tied to the day rule. So the 13:00 `[TEST]` create and resolve and the one replay post of `{demo_event}` reach the real API.
- Only `BETTERSTACK_AUTOPOST` waits. At milestone M3, 13:45, the owner reads one count from `/api/stats` and applies the rule (the 12 is a design choice, UNMEASURED):
  1. `jams_per_day_max` is 12 or fewer: `BETTERSTACK_AUTOPOST=true`.
  2. Else autopost stays off for the day.
- The floor is `major`, in the batch pass and live, always. Nothing moves it to `critical` on the day. `BETTERSTACK_MIN_SEVERITY` stays an env var with the default `major`; no rule changes it.
- `jams_per_day_max` = the number of owner jams (creates) on the busiest fully recorded day with the floor `major`. A fully recorded day is a Prague day entirely inside the recording: not the first (partial) day, not today; days with gaps count. Example: recording from 29 Nov 23:00 UTC, read on 9 Dec: 1 to 8 Dec are fully recorded. The batch pass computes it. Attached jams are not counted: they are no creates.
- Early-flood rule: if 3 creates land in the first 30 minutes after autopost is on, the owner pauses with `POST /admin/betterstack/pause`. This is a manual rule for the owner, not code.
- The batch count is an upper bound on jams. The batch pass reads no delays, so guard G1 always passes there; live, G1 can only remove jams. For creates it is a close guide, not a strict bound: removing an owner can leave two attached jams that then each become an owner. In a check over four recorded days the creates were the same with and without G1 (MEASURED 3 Dec 2026, throwaway script outside the repo).
- The flag rides on the next planned deploy after 13:45, the final deploy at the latest. It never causes a restart of its own.
- With autopost off no live jam is ever sent. The replay post ignores autopost (section 9).
- The batch pass prints jams per day: all jams, and owner jams (floor `major`).
- `notify_subscribers` is always false. `call`, `sms`, `push` and `critical_alert` are hard-coded false. No call, SMS or push is ever sent.
- At most 3 incidents are open at once (`BETTERSTACK_MAX_OPEN`).
- The deck draws its own Better Stack card, marked Illustrative; it never calls Better Stack and never uses a real incident id.

### 8.2 The create breaker (CORE)

- One rule replaces every older create limit: 6 creates in any 60 min trips the breaker (design choice, UNMEASURED).
- The window slides. It counts create calls that were sent, live and replay alike. A dry-run create is not counted; a create that was sent and failed with HTTP 5xx is counted. It counts creates only: no resolve, no lookup, and no jam with `part_of` set, because such a jam makes no call.
- So one event with many jams around one stop name is 1 create and cannot trip the breaker. The 8-jam SYNTHETIC vector of section 5.1 shows it: 8 jams, 1 create, breaker count 1 of 6. The window vector there gives 2 creates: breaker count 2 of 6.
- Once tripped it stays tripped. Time alone does not reset it. Only `POST /admin/betterstack/resume` clears it.
- While tripped, a create that would be sent is written as `suppressed`. Resolves are not blocked.
- The tripped flag is stored beside the pause flag under `DATA_DIR`, so a restart keeps it.

## 9. Past days and the one replay post

- Past days create no Better Stack incidents. Their cards say `REPLAYED DETECTION` and "Our detector would have fired at {t_detect}. No Better Stack incident existed then."
- One exception: the featured event `{demo_event}` is sent once through the real server path, `POST /admin/incident/{jam_id}` (bearer `ADMIN_TOKEN`, `no-store`, idempotent per `jam_id` as section 7 step 3 says). In the URL path the `jam_id` is sent with `>` as `%3E` and `@` as `%40`.
- The replay post creates the incident, then resolves it at once, in the same request (`resolved_by: "Fairy Lines detector (replay)"`): the 600 s window of a past jam has run out. No new route. A `mode: replay` entry is ignored by the tick resolve rule and the boot sweep.
- Post only 120 s or more after the last boot, with the feed healthy.
- An existing entry in state `suppressed`, `failed` or `dry_run` is replaced. An entry with `mode: replay`, state `open` and an `incident_id` (the create worked, the resolve did not) gets only the resolve call: answer 200, same body shape, no create, not counted by the breaker. `pending` or `resolved` blocks the post, and `open` with mode `live` also blocks the post (answer 409 with the existing id). Test vector: dry run on, post, dry run off, post again gives one incident.
- Check after the post: the 200 body must show `state: resolved` and `resolved_at` set. If not, post again once (it sends only the resolve). Then check the incident in Better Stack.
- `{demo_event}` is the jam named by `featured_jam_id` in `/api/stats`: the first row of `derived/demo_candidates.json` until this post names another jam, which then stays featured. The post records it in `derived/featured.json`, e.g. `{"jam_id": "U163Z2P>U237Z1P@20261209T124500Z"}` (owner 7.5; `replay_post` is its only writer, 7.4 and the API only read it; `contracts/module-interfaces.md`). Candidates for the featured jam and the doors are owner jams only (`part_of` null and at or above the floor), so `{demo_event}` always owns its incident and the replay post creates exactly that incident.
- Order: final deploy, then this post, then `warm.sh`.
- Its title prefix is `[REPLAY {event_date}]` and its metadata has `Mode: replay`. A replay post never carries `Mode: live`.
- Written form of `{event_date}`: the Prague date of the jam's `t_start`, as day and short English month name, with no leading zero and no year (`{D} {Mon}`).
- It ignores `BETTERSTACK_AUTOPOST`, which governs only automatic posts of live jams. It obeys `BETTERSTACK_DRY_RUN` and every other guard. Dry run is off from the 13:00 deploy (section 8.1), so the post reaches the real API. If dry run is still on, it sends nothing and the card says "DRY RUN, not sent".
- The app shows the stored answer: `#{incident_id}` and `{bs_status}` as Better Stack returned them (`{bs_status}` from the resolve answer), and `{bs_created_at}` as the create answer's time shown as `HH:MM:SS` Prague time.

## 10. Rehearsal

- A rehearsal runs with `BETTERSTACK_REHEARSAL` true.
- Every rehearsal incident carries `[TEST]` at the start of `name` and `summary`. When both prefixes apply, `[TEST] ` comes first: `[TEST] [REPLAY 9 Dec] ...`.
- Every rehearsal incident is deleted afterwards (`DELETE /api/v6/incidents/{incident_id}`, 204), not just resolved. The ids are in `responses[]` of the state file.
- Status reports stay off in a rehearsal.
- Before the pitch the open list is empty, or holds only a real live jam; the replay incident is already resolved.
- Flags on the day: `BETTERSTACK_REHEARSAL=true` and `BETTERSTACK_DRY_RUN=false` with the 13:00 deploy; `BETTERSTACK_REHEARSAL` cleared with the final deploy. `BETTERSTACK_AUTOPOST=true` only under the day rule of section 8.1, on the next planned deploy after 13:45 (M3). An env change restarts the API, so every flag rides on a planned deploy.

## 11. Environment variables

CORE:

| Name | Default | Note |
|---|---|---|
| `BETTERSTACK_TOKEN` | none (`sync: false`) | secret; server side only |
| `BETTERSTACK_REQUESTER_EMAIL` | none (`sync: false`) | must be a user of the account |
| `BETTERSTACK_AUTOPOST` | `false` | master switch for live jams; decided at M3, 13:45, section 8.1 |
| `BETTERSTACK_DRY_RUN` | `true` | build, do not send; set false with the 13:00 deploy, section 8.1 |
| `BETTERSTACK_TEAM_ID` | empty | optional |
| `BETTERSTACK_MIN_SEVERITY` | `major` | floor, see `severity.md`; `major` = 3 or more trams standing; always `major`, no rule changes it |
| `BETTERSTACK_MAX_OPEN` | `3` | |
| `BETTERSTACK_REHEARSAL` | `false` | adds `[TEST]` |
| `BETTERSTACK_INCIDENT_URL` | empty | optional; the incident page template, e.g. `https://uptime.betterstack.com/team/0000/incidents/{incident_id}`; Yevhenii pastes the value after the rehearsal incident shows the real URL; empty = `url` null, no button (section 2, "No link") |

STRETCH, each empty or `false` until its part is built:

| Name | Part |
|---|---|
| `BETTERSTACK_HEARTBEAT_URL` | S4 heartbeat |
| `BETTERSTACK_STATUS_REPORTS` | S3 status reports |
| `BETTERSTACK_STATUS_PAGE_ID` | S3 status reports |
| `BETTERSTACK_TRAM_RESOURCE_ID` | S3, the "Tram network (demo)" tile |

`ADMIN_TOKEN` protects the admin routes.

## 12. Fallback order

| Step | Path | When |
|---|---|---|
| A | Incidents API (sections 4.1 to 4.3) | default |
| C | The app's own card | always works |

Exact strings of C:

- `Better Stack call failed: HTTP {code}` followed by the raw error text.
- `DRY RUN, not sent`

Card of a jam with `part_of` set (incident card, the app and replay). It shows one line in place of its own incident lines:

- `part of #{incident_id}`, where `{incident_id}` is the id of the owner's incident. The line stays after that incident is resolved, also while the attached jam is still open (section 5.1).
- Owner in dry run: `part of {owner from_name} → {owner to_name}`, then `DRY RUN, not sent`.
- Owner's call failed: `part of {owner from_name} → {owner to_name}`, then `Better Stack call failed: HTTP {code}`.
- Owner with no incident id for any other reason (autopost off, `pending`, `suppressed`, or a past day that was never posted): `part of {owner from_name} → {owner to_name}`, then whatever the owner's own card says, or nothing if the owner shows no Better Stack card. The line `part of #` is never shown without an id that Better Stack returned.

Never a made-up id. The card never shows an id that Better Stack did not return, and never a status it did not return.

## 13. What is never done

- No subscriptions, and no subscriber is ever notified.
- No paging: no call, SMS, push or critical alert.
- No write for a bus or trolleybus.
- No write for a lone standing tram. It is a flag in `tram_flags[]`, never a jam.
- No create, comment or resolve for a jam with `part_of` set.
- No write caused by anything public: not a visitor tap, a closure, a door, the rewinder or an MCP tool.
- No Better Stack incident for a past day, except the one replay post.
- No escalation policy.
- The app's own uptime monitor is not used for tram status (it would mark the app degraded).
- No hand-typed call presented as the app's own.

## 14. Pre-day checklist for the owner

1. Token: a team-scoped Incidents token is in Render as `BETTERSTACK_TOKEN`. It is never pasted into chat or a file in the repo.
2. `BETTERSTACK_REQUESTER_EMAIL` is the login e-mail of a user of the account.
3. Defaults on Render: `BETTERSTACK_AUTOPOST=false`, `BETTERSTACK_DRY_RUN=true`, `BETTERSTACK_MIN_SEVERITY=major`, `BETTERSTACK_MAX_OPEN=3`, `BETTERSTACK_REHEARSAL=false`. The floor stays `major` all day.
4. Every test incident and test tile of 3 Dec is deleted. The open-incident list is empty.
5. The status page keeps subscriptions off.
6. STRETCH only: if the heartbeat (S4) is wanted, create it paused and store its full URL as `BETTERSTACK_HEARTBEAT_URL`. Its result on the free plan is not in the sheet, so it is UNMEASURED here.
7. STRETCH only: if status reports (S3) are wanted, create the one tile "Tram network (demo)" and store its id as `BETTERSTACK_TRAM_RESOURCE_ID`.
8. On the day, after the 13:00 deploy: one `[TEST]` create and resolve against the real API, then delete it. Dry run is off from that deploy (section 8.1).
9. On the day, at milestone M3, 13:45: read `jams_per_day_max` as the batch pass printed it. Apply the day rule of section 8.1: 12 or fewer sets `BETTERSTACK_AUTOPOST=true`; else it stays off. `BETTERSTACK_DRY_RUN` and the floor are not part of it. A changed flag rides on the next planned deploy. If 3 creates land in the first 30 minutes after autopost is on, pause with `POST /admin/betterstack/pause`.
10. On the day, after the final deploy: the one replay post (section 9). The 200 body must show `state: resolved` and `resolved_at` set; if not, post again once. Then check the incident in Better Stack, and that the card shows the id Better Stack returned.

## Open points for the owner

- **Breaker details.** D7 gives the one rule. This file adds: the window slides, replay and live creates both count, resolves are not blocked, the tripped flag survives a restart. Confirm or change.
