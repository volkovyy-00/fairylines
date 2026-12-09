# mocks/

FastAPI mock serving one schema-valid canned response for every CORE GET that `web/` calls (components.md 7.1). Bodies come from `fixtures/`. Cache-Control matches `contracts/cache-headers.md`.

```bash
uv venv .venv && source .venv/bin/activate
uv pip install -r requirements.txt -r requirements-dev.txt
python tools/build_fixtures.py
uvicorn mocks.app:app --host 127.0.0.1 --port 8099
```
