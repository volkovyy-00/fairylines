# Fairy Lines: sources

Moved from `docs/SPEC.md` (tag `spec-v4-full`), section 10, followed by the key list for every `[src-N]` marker in `docs/` and `contracts/`.

## Sources the build depends on

- Event: https://luma.com/spacexsi-il7n
- Golemio PID API docs and spec: https://api.golemio.cz/pid/docs/openapi/ · https://api.golemio.cz/docs/static/vp-output-gateway/openapi.json
- Golemio GTFS-RT feeds: https://api.golemio.cz/v2/vehiclepositions/gtfsrt/pid_feed.pb · https://api.golemio.cz/v2/vehiclepositions/gtfsrt/alerts.pb
- Golemio API keys: https://api.golemio.cz/api-keys · https://operator-ict.gitlab.io/golemio/documentation/en/open-data-api/
- Golemio PID module, public code and docs (vehicle id prefixes, `current_stop_sequence`, empty `speed`), read 3 Dec: https://gitlab.com/operator-ict/golemio/code/modules/pid
- PID open data and licence: https://pid.cz/en/opendata/ · https://data.pid.cz/PID_GTFS.zip
- PID surveys and capacity proxies: https://pid.cz/o-systemu/dopravni-pruzkumy/ · https://data.pid.cz/pruzkumy/2016_TRAM_sbornik.pdf · https://pid.cz/wp-content/uploads/system/zkouska_obsaditelnosti_sbornik_2016.pdf · https://www.dpp.cz/vozovy-park/metro/m1
- Better Stack: https://betterstack.com/pricing · https://betterstack.com/docs/uptime/api/getting-started-with-uptime-api/ · https://betterstack.com/docs/uptime/api/create-a-new-incident/ · https://betterstack.com/docs/uptime/api/create-a-new-status-page/ · https://betterstack.com/docs/uptime/cron-and-heartbeat-monitor/ · https://betterstack.com/docs/getting-started/integrations/mcp/
- Status page (ours): `https://fairylines.betteruptime.com/`, checked 5 Dec 2026: shows only resource status and status reports; API incidents do not appear.
- Better Stack Incidents API, OpenAPI file and the pages relied on (read 3 Dec): https://betterstack.com/openapi/latest/incidents.json · https://betterstack.com/docs/uptime/api/resolve-an-ongoing-incident/ · https://betterstack.com/docs/uptime/api/create-a-new-status-page-report/ · https://betterstack.com/docs/uptime/api/create-a-new-status-update/ · https://betterstack.com/docs/uptime/incoming-webhooks/
- IP Fabric: https://docs.ipfabric.io/latest/IP_Fabric_Settings/integration/mcp/ · https://ipfabric.io/blog/ip-fabric-mcp-server-for-enterprise-aiops/ · https://ipfabric.io/network-planning-change-management/ · https://ipfabric.io/ip-fabric-guided-demo/ · https://ipfabric.io/wp-content/uploads/2024/08/CS_DPP_2024.pdf
- Christmas market locations (decoration pins): https://trhypraha.cz/ · https://www.vanocnitrhy.cz/ · https://prague.eu/en/christmas-markets/
- Basemap: https://docs.protomaps.com/guide/getting-started · https://docs.protomaps.com/basemaps/maplibre
- Render: https://render.com/pricing · https://render.com/docs/disks · https://render.com/docs/free · https://render.com/docs/web-service-caching · https://render.com/docs/blueprint-spec · https://render.com/docs/compute-plans · https://render.com/docs/deploys · https://render.com/docs/health-checks · https://render.com/docs/outbound-bandwidth · https://render.com/docs/platform-maintenance · https://render.com/docs/python-version · https://render.com/docs/ssh · https://render.com/docs/web-services · https://render.com/docs/websocket · https://render.com/articles/why-does-my-render-app-time-out-after-30-seconds
- Read 3 Dec for the build day and the pitch (Render static sites and rewrites, Cursor Projects and Builds, Meet bitrates): https://render.com/docs/static-sites · https://render.com/docs/redirects-rewrites · https://cursor.com/docs/agent/projects · https://cursor.com/docs/cloud-agent/builds · https://cursor.com/docs/cloud-agent/setup · https://knowledge.workspace.google.com/admin/meet/prepare-your-network-for-meet-meetings-and-live-streams
- Load test: https://grafana.com/docs/k6/latest/
- Frontend: https://maplibre.org/maplibre-gl-js/docs/guides/v5-to-v6-migration-guide/ · https://github.com/maplibre/maplibre-gl-js/releases · https://github.com/visgl/deck.gl/blob/master/docs/developer-guide/building-apps.md (why deck.gl was dropped) · https://github.com/GoogleChrome/lighthouse/blob/main/docs/throttling.md · https://infrequently.org/2025/11/performance-inequality-gap-2026/
- QR: https://www.npmjs.com/package/uqr (0.1.3) · https://www.npmjs.com/package/qrcode (1.5.4) · https://is.gd/privacy.php (why no shortener)
- Google Meet: https://workspaceupdates.googleblog.com/2020/04/high-quality-video-audio-meet.html · https://support.google.com/meet/answer/9308856 · https://support.google.com/a/answer/1279090
- Internal measurements (not public): our own lake query, 3 Dec 2026 (30 Nov 10:52 to 3 Dec 14:59, 16.1 M rows: the featured event, the runner-ups, the night waits) · Q7 reporting-interval check, 3 Dec 2026 (trams, Wed 2 Dec: time between fresh fixes) · Better Stack free-plan tests, 3 Dec 2026 (owner's account)

## Capacity (from spec section 3)

- **Capacity.** Per vehicle at ROPID "standard 100 %", as frozen in `contracts/capacity.yaml`. ROPID's planning standard reads "Jednovozové soupravy T3, T6 69 osob … Kloubové soupravy KT8, 14T, 15T 138 osob" [src-16]. DPP lists "Kapacita vozidla" 282 (M1) and 254 (81-71M) without saying per car or per train [src-17], so the per-train value is [UNKNOWN] and is a proxy. Every proxy is flagged `proxy: true` in `capacity.yaml` and drives MODELLED chips.

  | GTFS route_type | Mode | Capacity | Source |
  |---|---|---|---|
  | 0 | tram | 138 | ROPID tram standard (KT8/14T/15T and 2×T3) [src-16] |
  | 3 | bus | 60 | ROPID 2016 occupancy test, standard 12 m low-floor bus (SdN) [src-18] |
  | 11 | trolleybus | 90 | same test, 18 m articulated class (KbN), proxy |
  | 1 | metro | 1,270 per train | 5 cars × 254 (DPP 81-71M "Kapacita vozidla"), proxy |
  | 2 | rail | 300 per train | proxy [UNKNOWN] |
  | 4 | ferry | 50 | proxy [UNKNOWN] |
  | 7 | funicular | 100 | proxy [UNKNOWN] |

## Source keys

Every `[src-N]` in `docs/` and `contracts/` points here. "Fetched" is the day the page was read for the spec; a quote beside a marker is the wording seen that day.

| Key | URL | Fetched |
|---|---|---|
| src-1 | https://luma.com/spacexsi-il7n | 29 Nov 2026, 30 Nov 2026, 3 Dec 2026 |
| src-2 | https://ipfabric.io/blog/ip-fabric-mcp-server-for-enterprise-aiops/ | 29 Nov 2026 |
| src-3 | https://ipfabric.io/network-planning-change-management/ | 29 Nov 2026 |
| src-4 | https://ipfabric.io/wp-content/uploads/2024/08/CS_DPP_2024.pdf | 29 Nov 2026 |
| src-5 | https://betterstack.com/docs/getting-started/integrations/mcp/ | 29 Nov 2026 |
| src-6 | https://cursor.com/docs/agent/projects | 30 Nov 2026 |
| src-7 | https://pid.cz/o-systemu/dopravni-pruzkumy/ | 29 Nov 2026 |
| src-8 | https://api.golemio.cz/docs/static/vp-output-gateway/openapi.json | 29 Nov 2026 |
| src-9 | https://maplibre.org/maplibre-gl-js/docs/guides/v5-to-v6-migration-guide/ | 30 Nov 2026 |
| src-10 | https://cursor.com/docs/cloud-agent/builds | 3 Dec 2026 |
| src-11 | https://render.com/docs/platform-maintenance | 30 Nov 2026 |
| src-12 | https://render.com/docs/health-checks | 30 Nov 2026 |
| src-13 | https://betterstack.com/openapi/latest/incidents.json | 3 Dec 2026 |
| src-14 | https://pid.cz/en/opendata/ | 29 Nov 2026 |
| src-15 | https://render.com/docs/outbound-bandwidth | 30 Nov 2026 |
| src-16 | https://data.pid.cz/pruzkumy/2016_TRAM_sbornik.pdf | 29 Nov 2026 |
| src-17 | https://www.dpp.cz/vozovy-park/metro/m1 | 29 Nov 2026 |
| src-18 | https://pid.cz/wp-content/uploads/system/zkouska_obsaditelnosti_sbornik_2016.pdf | 29 Nov 2026 |
| src-19 | https://pypi.org/project/gtfs-realtime-bindings/ | 30 Nov 2026 |
| src-20 | https://render.com/docs/disks | 30 Nov 2026 |
| src-21 | https://infrequently.org/2025/11/performance-inequality-gap-2026/ | 30 Nov 2026 |
| src-22 | https://github.com/GoogleChrome/lighthouse/blob/main/docs/throttling.md | 30 Nov 2026 |
| src-23 | https://render.com/docs/web-service-caching | 30 Nov 2026, 1 Dec 2026 |
| src-24 | https://api.golemio.cz/pid/docs/openapi/ | 29 Nov 2026 |
| src-25 | https://api.lkod.cz/lod/03bdf7d6-a255-4e22-83f9-4b17b6822602/catalog/946fd8ea-e0b3-404d-8fe6-f5b1ba0be1b0 | 29 Nov 2026 |
| src-26 | https://render.com/pricing | 30 Nov 2026 |
| src-27 | https://betterstack.com/pricing | 29 Nov 2026 |
| src-28 | https://cursor.com/docs/cloud-agent/setup | 1 Dec 2026 |
| src-29 | https://render.com/docs/node-version | 30 Nov 2026 |
| src-30 | https://render.com/docs/deploy-hooks | 30 Nov 2026 |
| src-31 | https://render.com/docs/python-version | 30 Nov 2026 |
| src-32 | https://render.com/docs/free | 29 Nov 2026 |
| src-33 | https://render.com/docs/compute-plans | 30 Nov 2026 |
| src-34 | https://render.com/docs/static-site-headers | 1 Dec 2026 |
| src-35 | https://render.com/docs/redirects-rewrites | 30 Nov 2026 |
| src-36 | https://render.com/articles/why-does-my-render-app-time-out-after-30-seconds | 30 Nov 2026 |
| src-37 | https://render.com/docs/ssh | 30 Nov 2026 |
| src-38 | https://workspaceupdates.googleblog.com/2020/04/high-quality-video-audio-meet.html | 30 Nov 2026 |
| src-39 | https://support.google.com/a/answer/1279090 | 30 Nov 2026 |
| src-40 | https://is.gd/privacy.php | 30 Nov 2026 |
| src-41 | https://knowledge.workspace.google.com/admin/meet/prepare-your-network-for-meet-meetings-and-live-streams | 3 Dec 2026 |
