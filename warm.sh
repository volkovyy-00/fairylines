#!/usr/bin/env bash
# Warm the public URL list from contracts/warm-urls.txt (components.md 7.11).
# Kickoff DECIDED 3.3: pass on expected status + Cache-Control; print CF-Cache-Status;
# do NOT require HIT (edge cache through rewrites is BYPASS).
set -euo pipefail

BASE="${BASE_URL:-https://fairylines.app}"
API_HOST="${API_HOST:-https://fairylines-api.onrender.com}"
ROOT="$(cd "$(dirname "$0")" && pwd)"
LIST="$ROOT/contracts/warm-urls.txt"

need() { command -v "$1" >/dev/null 2>&1 || { echo "missing $1" >&2; exit 1; }; }
need curl
need python3

echo "warm.sh BASE=$BASE API_HOST=$API_HOST"

# Resolve placeholders from live API when available; fall back to fixtures/meta.
resolve_py=$(cat <<'PY'
import json, os, sys, urllib.request
base = os.environ["BASE"]
api = os.environ["API_HOST"]
meta_path = os.path.join(os.environ["ROOT"], "fixtures", "meta.json")
featured = None
try:
    with urllib.request.urlopen(api + "/api/stats", timeout=5) as r:
        stats = json.load(r)
        featured = stats.get("featured_jam_id")
except Exception as e:
    print(f"# stats fetch skipped: {e}", file=sys.stderr)
if not featured and os.path.exists(meta_path):
    featured = json.load(open(meta_path))["sample_jam_id"]
presets = []
try:
    with urllib.request.urlopen(api + "/api/presets", timeout=5) as r:
        presets = json.load(r)
except Exception as e:
    print(f"# presets fetch skipped: {e}", file=sys.stderr)
    # fixture presets
    p = os.path.join(os.environ["ROOT"], "fixtures", "api", "presets.json")
    if os.path.exists(p):
        presets = json.load(open(p))

def enc(s: str) -> str:
    return s.replace(">", "%3E").replace("@", "%40")

print(json.dumps({"featured": featured, "presets": presets}))
PY
)

export ROOT BASE API_HOST
RESOLVED=$(python3 -c "$resolve_py")
FEATURED=$(python3 -c 'import json,os,sys; print(json.loads(os.environ["RESOLVED"]).get("featured") or "")' )
export RESOLVED

encode_id() { python3 -c 'import sys; print(sys.argv[1].replace(">","%3E").replace("@","%40"))' "$1"; }

warm_once() {
  local path="$1"
  local url="${BASE}${path}"
  local hdr
  hdr=$(curl -sS -o /dev/null -D - -L --max-redirs 5 "$url" || true)
  local code
  code=$(printf '%s' "$hdr" | awk 'BEGIN{c=""} /^HTTP/{c=$2} END{print c}')
  local cache
  cache=$(printf '%s' "$hdr" | awk -F': ' 'tolower($1)=="cache-control"{print $2}' | tr -d '\r' | tail -n1)
  local cf
  cf=$(printf '%s' "$hdr" | awk -F': ' 'tolower($1)=="cf-cache-status"{print $2}' | tr -d '\r' | tail -n1)
  printf '%s\tstatus=%s\tcache-control=%s\tcf=%s\n' "$path" "${code:-err}" "${cache:--}" "${cf:--}"
}

# Expand a minimal warm subset that always runs (placeholders resolved where possible).
PATHS=(
  /
  /manifest.json
  /live/latest.json.gz
  /api/incidents/live
  /api/stats
  /api/topology
  /api/presets
  /api/history/index
)

if [[ -n "$FEATURED" ]]; then
  PATHS+=("/api/incident/$(encode_id "$FEATURED")")
fi

# Presets → closure now + fixed mark
while IFS= read -r line; do
  PATHS+=("$line")
done < <(python3 - <<'PY'
import json, os
data = json.loads(os.environ["RESOLVED"])
from datetime import datetime
from zoneinfo import ZoneInfo
now = datetime.now(ZoneInfo("Europe/Prague"))
mark = now.strftime("%Y%m%dT%H%M")
mark = mark[:-1] + "0"  # coarse; warm only needs a mark
presets = data.get("presets") or []
if isinstance(presets, dict):
    presets = presets.get("presets") or []
for p in presets:
    t = p.get("target") or ""
    m = p.get("minutes") or 30
    enc = t.replace(">", "%3E").replace("@", "%40")
    print(f"/api/closure/now/{enc}/{m}")
    print(f"/api/closure/{mark}/{enc}/{m}")
PY
)

echo "# requesting each URL twice (print CF-Cache-Status; HIT not required — kickoff 3.3)"
for path in "${PATHS[@]}"; do
  warm_once "$path"
  warm_once "$path"
done

echo "# /healthz on API host (expect <100ms, build idle|running|interrupted)"
curl -sS -o /tmp/fl-healthz.json -w 'healthz_http=%{http_code} time_total=%{time_total}\n' \
  -D - "$API_HOST/healthz" | awk 'tolower($0) ~ /cache-control|http\//'
cat /tmp/fl-healthz.json; echo
