# fairylines

**Fairy Lines.** Prague trams drawn as Christmas lights — live jam detection, Snowdrift forecasts, and a recorded-history rewinder.

Open it: https://fairylines.app/

## Built today vs before

**Before 9 Dec:** the Pi recorder, lake/GTFS samples, frozen contracts under `contracts/`, design docs, and the pitch deck (outside this repo).

**Built on 9 Dec (app code):** dependency pins, M0 skeleton (`/healthz`, App slots, `clock.ts`, map stub, basemap in `web/public/`), fixtures/mocks, Render record (`render.yaml`), `warm.sh` / load smoke, and the lane implementations that merge through the day.

## Quick start (agents)

```bash
uv venv .venv && source .venv/bin/activate
uv pip install -r requirements.txt -r requirements-dev.txt
python tools/build_fixtures.py
pytest
bash -lc 'cd web && npm ci && npm run build'
uvicorn mocks.app:app --port 8099   # optional local mock
```

Spec: [`docs/SPEC.md`](docs/SPEC.md). Contracts: [`contracts/README.md`](contracts/README.md).
