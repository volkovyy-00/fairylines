# QA.md — Fairy Lines build day

Living log for L1 scaffold / deploy. Contract rulings stay in the coordinator `notes.md` Decisions; copied to `docs/DAY-DECISIONS.md` at M4.

## Waivers / notes

- Kickoff **3.2**: `samples/lake/` exists — fixtures are small derived files; tests read Parquet/GTFS from `samples/`. The 7.1 “one real stall with its alerts rows” acceptance uses the sample-day alerts under `samples/lake/alerts/` (Palmovka alert present) plus the fixture jam file for that window.
- Kickoff **3.3**: Edge Caching stays None / rewrites BYPASS — `warm.sh` and smoke do **not** require `CF-Cache-Status: HIT`. They print the header and pass on status + Cache-Control + `/healthz` timing.
- Kickoff **3.4**: `render.yaml` is the record only; owner applies values by hand (no Blueprint apply).

## Evidence log

| When | What | Result |
|---|---|---|
| Foundation | install + import smoke | PASS (PR #2) |
| M0 | `/healthz` + `npm run build` + clock encode | PASS (PR #3) |
| Fixtures/mocks | schema tests + mock CORE GET curls | (this PR) |

## Deploy checklist (owner clicks)

See kickoff §6: A-web, A-api, B, C, D.
