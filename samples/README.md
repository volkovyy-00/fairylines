<!-- Tier: CORE -->

# samples/

This file says what must be in `samples/` so that component 7.1 can build `fixtures/` and component 7.11 can build the warm list. No real data is committed with this file.

## What must exist

The rule is the `samples/` section of `contracts/README.md`. This list follows it exactly. It covers the hours of `{sample_event}`, from the hour before the stall to the hour after it clears (UTC hour partitions; Prague hour minus 1 in December), for every lake table:

1. `samples/lake/positions/dt=YYYY-MM-DD/h=HH.parquet`, one file per hour of that window: real recorder rows, tram rows included, columns of `contracts/schemas/lake.json` (`PositionsRow`).
2. `samples/lake/stop_updates/dt=YYYY-MM-DD/h=HH.parquet`, the same hours, columns of `contracts/schemas/lake.json` (`stop_updates`).
3. `samples/lake/alerts/dt=YYYY-MM-DD/h=HH.parquet`, the same hours, columns of `contracts/schemas/lake.json` (`alerts`). The acceptance test of component 7.1 needs these rows: the fixture day must hold one real stall with its `alerts` rows (`contracts/components.md`, 7.1 Acceptance).
4. `samples/lake/manifest.json`, as the recorder wrote it.
5. `samples/gtfs/PID_GTFS_YYYY-MM-DD.zip`, the timetable of that day (the service date of the sample).
6. One raw `.pb.gz` from the same window, as the recorder wrote it (`raw/YYYY-MM-DD/HH/<unix_ts>_<feed>.pb.gz`, `docs/PRE-DAY.md`), under `samples/raw/`.

- Size: about 23 MB per recorded hour (MEASURED 30 Nov 2026, on the Pi).
- How: plain Git, no LFS. Each file is under 100 MB.
- No stop name, date or time of the event is typed in the repo. No file names the event by hand. Every `YYYY-MM-DD`, `HH` and `{...}` above is a placeholder.

## Who uses it

- Component 7.1 (`contracts/components.md`) builds `fixtures/` from it.
- Component 7.11 builds the warm list from it.

## If real data cannot be committed

If real data cannot be committed (size, licence), the directory holds this README plus a `samples/SOURCE.txt` naming where the files live on the Pi and the sha256 of each; the scaffold agent builds fixtures from synthetic rows of the same columns and says so.

## Owner

Yevhenii, before 9 Dec. `{sample_event}` is given in the kickoff message. It is any one real recorded jam that the owner picks; it need not be the featured jam `{demo_event}`.
