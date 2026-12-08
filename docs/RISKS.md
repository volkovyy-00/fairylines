# Human reference. Build agents do not read this. Not a spec.

Text moved out of `docs/SPEC.md` on 5 Dec 2026, word for word, so the spec holds only what build agents need. Section and risk numbers below refer to `docs/SPEC.md` as of commit dbb4b35 (before this move). The rules found only here were moved to their contracts, not here.

## From the SPEC intro

**What you can do with it.** Watch every tram move. When a tram gets stuck and others pile up behind it, Fairy Lines spots the jam, opens a real Better Stack incident by itself, and resolves it when the trams move again. That is monitoring with rapid reaction. It draws the Snowdrift (the blast radius): the queue behind the blocked track in 10, 20 and 30 minutes. On your phone or laptop you can tap "Block the track here" and run time forward up to 60 minutes. You can also rewind: one track runs over the whole recording since 30 November, ten advent bulbs each pick their day, and the featured door replays the biggest recorded jam. All of this is CORE (built first). STRETCH (built only if time allows) adds the jump from each other day's bulb to its worst jam, smoother scrubbing, desktop panels and more.

**Why it fits this hackathon.** The host, IP Fabric, builds live copies (digital twins) of company computer networks, so engineers can ask "what breaks if this link fails?" Fairy Lines asks the same thing about the network every judge rode in on that morning: a tram stops, what backs up behind it? The afterparty sponsor, Better Stack, sells incident tracking, and the jam lands there as a real incident. Mission: Untangle the lights.

**How it gets built.** Solo, on the day, by a Cursor Project (a coordinator agent that plans the work and runs the build agents): about 4-4.5 h net build inside 6.5 h wall time. The only things prepared beforehand are the recorder and its recorded data, the specs, the designs, the prompts plus the Cursor environment files (toolchain only), and the pitch deck (outside this repo).

**How it's shown.** A 60-second pre-built HTML deck in one Chrome tab shared over Google Meet, not part of this build. Seven beats, a scripted simulation of the app, no network calls. It ends on a QR code to the app at `https://fairylines.app/`, where the real thing is: live trams, the rewinder, Block the track here.

**How to read the rest.** This file is the product and the brief: sections 1 to 4 and 6 describe the idea, the data, the architecture and the screens; section 7 is the brief for the coordinator agent (goal, constraints, definition of done, tiers, cut order); section 8 is the demo and section 9 the risks. Everything else lives beside it and is not repeated here:

Doors open at 10:00, presentations run 17:00-18:00 and winners are announced at 18:15 [src-1].

## From the old SPEC sections 1 and 2

Moved word for word on 5 Dec 2026 from the title, pitch and "What makes it win" of `docs/SPEC.md` as of commit dbb4b35. Pitch and room context, not a build rule.

**Fairy Lines: a smart monitoring and digital twin platform for Prague trams, wired like a string of fairy lights.**

Every tram in Prague is a moving light on the map, recorded since {first_ts} (30 Nov 2026) and still streaming live; when a tram gets stuck and others pile up behind it, the twin spots the jam, opens and later resolves a real Better Stack incident by itself, and draws the Snowdrift (the blast radius): the queue behind the blocked track at +10, +20 and +30 minutes. Then scan the QR to block a stretch of track yourself and run time forward up to 60 minutes, or rewind to any recorded moment since 30 Nov.

**Wow (the "is this real?" moment).** Two moments. On stage, a scripted 60 s deck: fairy-light trams, three jams, tap one, rewind it, a Better Stack incident opens and resolves, block a track. Then the QR: about 50 people open the real app, see live trams, rewind real jams and block track themselves. The deck is the trailer; the app is real. `{demo_event}` is behind the featured door.

**Scale you can count.** Counters on screen, all {computed}: snapshots recorded, vehicle positions, stop-time updates, trips, days. One snapshot already holds 1,321 vehicles and 47,316 stop-time updates [MEASURED 29 Nov, 18:33 CET]. The static twin has 864 routes, 77,789 trips, 1,567,233 stop times and 18,442 boarding stops [MEASURED 29 Nov from PID_GTFS.zip].
Two more counters, also {computed} by the batch pass: tram jams detected in the recording since {first_ts} (`{jams_total}`), and the median lead over the open feed, always shown with its base: `{lead_n}` of `{jams_total}` jams had an official alert (`contracts/placeholders.md`, section 2).

**Room fit.**
- IP Fabric sells a network digital twin. Its own pages use "what-if" scenarios and "Identify the blast radius of any change before you make it" [src-2, src-3]. Fairy Lines uses the same verbs on a network every judge rode that morning: topology, snapshots, what-if, blast radius. Blast radius is the literal feature here: the Snowdrift. What-if is "Block the track here".
- IP Fabric already mapped this operator's IT network: "IP Fabric discovered DPP's network of 1,200 managed devices in under 30 minutes." across "96 locations" [src-4]. The line "You twinned DPP's network. I twinned DPP's other network." does not fit the 60-s deck script; it goes in the README and on the app About panel.
- The jury for 9 Dec is [UNKNOWN]. Judging criteria are not published [src-1].
- Better Stack sponsors the afterparty [src-1] and sells incidents, status pages, heartbeats and an MCP server with write tools ("Create incident", "Create status page report") [src-5]. The detector opens and resolves a real incident in their product by itself, behind guards (CORE). Create, comment and resolve by API all passed on the free plan [MEASURED 3 Dec 2026, the owner's API tests]. Comments as a jam grows, status reports and a heartbeat are STRETCH.
- **Mission claimed: Untangle the lights** ("Networks & dependencies: Map connections, uncover hidden dependencies, or troubleshoot a tangled system." [src-1]). The hidden dependency is shared track: one stuck tram holds every line behind it. It is the only mission said aloud.

**Why teams cannot match it.**
- The data cannot be bought on the day. There is no public archive of PID positions; none was found in the catalogue or the API spec on 29 Nov. The recordings exist only for whoever started early; the true start is `{first_ts}` in the manifest.
- A team of three writes three things in about 4-4.5 h net build inside 6.5 h wall time. A Cursor Project runs as many agents in parallel as the work needs, on frozen contracts [src-6].
- Most teams starting after the 10:30 kickoff will build LLM wrappers on missions 3 and 4. Nobody else will have ten days of recorded positions to run a jam detector over, or a rewinder across them.
- Fifty people leave the room having blocked a stretch of track on their own phone and watched the queue grow behind it.

## From SPEC section 3

- **Riders.** No machine-readable ridership exists. Station and line counts are published only as survey PDFs from 2015 (metro) and 2016 (tram) [src-7]. The twin counts trams, never people. Where a rider figure is needed it is bandwidth: scheduled vehicles per hour × vehicle capacity, in places per hour past a point.

- GTFS-RT delay is the operator's own estimate, not ground truth. The feed also carries forecast delays for stops not yet reached (every one of the 47,316 stop-time updates in the sample had a delay [MEASURED 29 Nov]); only delays at stops already passed count as observed.

- **Who is watched.** Trams in full. Buses and trolleybuses get one flag (standing 2 h within 50 m, CORE, listed, not drawn) that never opens an incident. A lone tram is never a jam: after 10 min standing with no queue behind it, it gets one small map marker (lone-tram flag, CORE, live only) and nothing else. Metro and trains are display only: 44 metro vehicles were in the sample [MEASURED 29 Nov], and whether their positions are GPS or timetable-inferred is [UNKNOWN].

- Read-only by design: the twin never writes to any transit system, which mirrors IP Fabric's own read-only stance.

## From SPEC section 4

- The Pi keeps recording, so whatever happens live on 9 Dec can be replayed the same afternoon.

This is about the upstream feed, not about venue Wi-Fi.

**Golemio key budget.** Golemio allows one API key per user, so the Pi recorder and Render's poller share it (Yevhenii, 30 Nov). The limit is "20 requests per 8 seconds" per key (`docs/PRE-DAY.md`). Pi: `pid_feed.pb` every 10 s plus `alerts.pb` every 60 s, about 0.12 requests per second. Render: one poller process (never one per worker or per visitor), `pid_feed.pb` every 10 s plus `alerts.pb` every 60 s, the same again. Together about 0.23 requests per second against 2.5 allowed, roughly 9% (derived). On 429 or 5xx Render backs off exponentially, honours `Retry-After` and waits at least 30 s before retrying, so the recorder always has priority; phones never call Golemio.

## From SPEC section 6

Material 3 bottom sheets are a visual reference only.

## From SPEC section 7

Capacity (estimate): 860-970 agent-minutes with 6 agents, 1,150-1,300 with 8, at about 60 % useful time per agent, so CORE at about 875 leaves about -15 to 95 min spare with 6 agents and about 275-425 with 8 (estimate), and everything does not fit reliably. The hour freed by dropping the pitch page is spent on the five app additions (tap-a-jam, "Jams here since", Time of day, km, cleared jam)

| | **CORE total** | | 650 - 45 + 95 = 700 component work + 175 integration and bug-fixing (25 %) = **about 875** (range about 595-1,295; estimate) | |

| | **Everything** | | CORE 875 + STRETCH 280 component work + 84 integration (30 %) = 364; in all **about 1,240** (range about 870-1,920; estimate) | |

- **Cursor Project cautions** [SOURCED: Cursor docs and forum, fetched 3 Dec 2026; wording not re-checked]. Projects is in beta. An agent that starts on the default branch may boot from the commit recorded in the active Build, not from the latest `main`, unless "Update stale builds" is on with a staleness threshold of 0: set it to 0 before 10:30 and confirm that an agent started after M0 sees the skeleton. The install step holds the toolchain only, so after M0 every agent runs `uv pip install -r requirements.txt` and `npm ci` itself. The docs do not say how parallel branches are merged or how many agents a coordinator may start (8 at once is the one published figure, and it predates Projects): the coordinator merges small and often, and if the Project stalls Yevhenii starts agents by hand, one per sub-section below.

## Risks and mitigations (the old spec's risk list, ranked by what kills the demo)

Risks 12, 17 and 19 are not repeated here: their rules are in `contracts/components.md` 7.6, 7.8 and 7.9, `contracts/openapi.yaml`, `contracts/load-test.md` and `docs/SPEC.md` section 4 ("Golemio key budget").

1\. **The day is tight.** CORE needs about 875 agent-minutes (range about 595-1,295) against a capacity of 860-970 with 6 agents and 1,150-1,300 with 8 (all estimates; nothing of this has been built before), and one serial chain sets the clock (section 7, Schedule). Mitigation: GO/NO-GO at 13:00 and 14:45, freeze at 15:30; STRETCH is built only if the 14:45 checkpoint is green; no CORE part depends on a STRETCH part. Cut: STRETCH rows from the last one up (tier table, section 7); then the map tap of 6a, then the "Jams here since" row.

2\. **The Cursor Project behaves differently from the plan.** The cautions and the stale-commit trap are in section 7 (hard constraints); the staleness threshold is 24 h by default and 0 means always pull [src-10]. The repo's first Build is made on 8 Dec, so on the day it is under 24 h old and agents could start without the merged scaffold. Mitigation: set the threshold to 0, confirm one successful Build on 8 Dec, check the plan includes Projects, and run a toy Project on an unrelated empty repo before the day. Fallback: start 5-6 cloud agents by hand from the per-agent prompts.

3\. **Recorder dies unnoticed, or the Pi drops off the network.** Running since 30 Nov. Kuma push alert on missed writes (live); `verify.py` every morning; the Pi's nightly backup upload, which has caused outages before, is paused until 10 Dec.

4\. **Render service unavailable during the pitch** (deploy, plan change, maintenance, crash). A disk means a single instance with no failover. The freeze of section 4 ("Hosting") holds; auto-deploy off on the API; check for maintenance notices on 8 Dec (paid services get advance notice [src-11]); `/healthz` isolated from compute (an instance failing checks for 60 s is restarted [src-12]); pre-warm; smoke test.

5\. **The detector floods or misses on real data.** The thresholds are tuned on one day of tram data, Wed 2 Dec [MEASURED, Q7 reporting-interval check, 3 Dec 2026]. The false-alarm rate is UNMEASURED. Mitigation: the guards of section 4 (autopost off and dry-run on by default, the severity floor, the cap on open incidents, the breaker, the mass-event guard). The batch pass prints the jams per recorded day, and autopost is switched on at M3 only under the rule of section 8 (12 or fewer creates on the busiest day, else off).

6\. **The featured event is weaker or messier than hoped.** Nothing about it is typed in advance: the batch pass picks the top owner jam, and a big disruption is split into several jams by direction and platform pair, which share one incident. Mitigation: every on-screen value is a placeholder filled from the batch pass; the stop-area headline shows the size of the whole disruption without changing what is detected; the deck makes no lead claim; a weaker event is shown with its true size. An advent door for a day with no jam says so.

7\. **Detection cannot be faster than about 4 minutes.** A moving tram sends a fresh fix every 52 s (median) and a standing tram about every 75 s [MEASURED 2 Dec, one day; component 7.4], and a stall needs 240 s with 3 fresh fixes. Expected latency is about 4-6 min downtown and 6-9 min on a single-line stretch (UNMEASURED estimate). Mitigation: the deck promises no number and never says 'instantly'; the app shows the measured `{detect_latency}`; the words are 'monitoring' and 'rapid reaction'.

8\. **Better Stack writes fail.** Create, comment and resolve by API pass on the free plan [MEASURED 3 Dec, owner's tests]. The fallback order of component 7.5 ends in our own honest card, never a fake id. Cut first: the STRETCH extras (comments, reopen, status reports).

9\. **First-seen alert times are unusable after a recorder gap, and a judge may attack the lead claim or the forecast.** `alerts.snapshot_ts` is the open feed's own timestamp as our recorder stored it (60 s poll), not the operator's clock. If a gap from the manifest, or the start of recording, falls inside the search window, the outcome is D. The lead is in the app only, with the alert's own start time beside it, and is never spoken. Mitigation: the one rule of section 8 and its five wordings; the words "open feed"; the stored rows behind both clocks; a MODELLED chip on every forecast, with observed standing trams drawn separately from the modelled queue.

10\. **The public status page reads as an official notice.** A public page that lists tram trouble could be taken for the operator's. Status reports are STRETCH and off by default (`BETTERSTACK_STATUS_REPORTS`). If switched on: one neutral tile "Tram network (demo)" with a disclaimer; `notify_subscribers` always false (subscriptions return 403 on the free plan [MEASURED 3 Dec, owner's tests]). The app's own uptime monitor is never used for tram status. The deck shows the status page URL as text only and never implies a tram incident is listed there; incidents made through the API do not appear on the public page.

11\. **Scheduled night waits look like stalls.** Night trams wait 5-8 min at an interchange [MEASURED, lake query 3 Dec 2026]. The `scheduled_holds` list in `contracts/detector.yaml` (guard G2) keeps those stops from starting a stall clock between 00:00 and 05:00, but only its first entry is measured; other stops are UNMEASURED. Mitigation: the delay guard G1, the severity floor and the breaker still apply; the batch pass lists every jam it finds between 00:00 and 05:00, and they are read before autopost is switched on.

13\. **The deck turns to mush over Meet, or the narration outruns the pacing.** All 7 beats stay; the script is cut, not the beats (at most 100 words; rules: `contracts/pitch.md`). Mitigation: two Meet rehearsals with a phone receiver by 8 Dec, an MP4 fallback; no Q&A slot; the QR stays on screen after 1:00 until the host moves on.

14\. **Frame rate or load time collapses on phones.** The phone draws trams only (300 to 400), sliding (tails are S10): 50 fps measured on an iPhone at 380 trams with tails, 30 is the bar. Budget checked in CI; the map's acceptance includes the 4x CPU throttled run (component 7.8); a browser without WebGL2 gets one line of text (the list-only sheet is S0e). If fps drops below 30: the jam pulse goes first (steady red), then tails; then trams jump to each new fix without sliding (the static-point run of component 7.8).

15\. **The custom domain, TLS or a Render hostname is not as planned.** Buy and attach the domain in the first days of December, and check it resolves with TLS on 8 Dec; the deck's QR is a fixed image of `https://fairylines.app/`, regenerated from the `onrender.com` host (one constant) if the domain fails the 8 Dec check. A hostname can carry a suffix if the name is taken: both services are created before the day, so read the real `onrender.com` hostnames from the Dashboard and put the API's into the static-site rewrite rules in `render.yaml`.

16\. **PID changes the GTFS format** ("may be … modified without prior warning" [src-14]). Every daily zip is archived; pin the build to the last good day.

18\. **Tokenless feed access disappears.** It is undocumented. The recorder sends a key from day one.

20\. **Render bandwidth or build-minute overage.** Hobby includes 5 GB outbound and 500 build minutes; overage is billed ($0.15/GB, $5 per 1,000 minutes) rather than spinning services down [src-15]. Previews off; manual API deploys only; about 1 MB first load per phone.

21\. **A judge notices that the deck is scripted, or that the featured event differs from the deck.** The voice never says live over it; the Better Stack card says Illustrative; B4's phone says REPLAY.
