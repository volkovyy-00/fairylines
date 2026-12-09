// CORE smoke test (components.md 7.11 / contracts/load-test.md):
// k6 v2.4.0, 50 VUs, 60 s over the warm list. Pass = zero unexpected statuses
// and /healthz under 100 ms on the API host before and after.
import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  vus: 50,
  duration: "60s",
  thresholds: {
    checks: ["rate==1"],
  },
};

const BASE = __ENV.BASE_URL || "https://fairylines.app";
const API = __ENV.API_HOST || "https://fairylines-api.onrender.com";
const TOKEN = __ENV.ADMIN_TOKEN || "";

http.setResponseCallback(http.expectedStatuses({ min: 200, max: 299 }, 503));

function authHeaders() {
  return TOKEN ? { Authorization: `Bearer ${TOKEN}` } : {};
}

function healthzOk() {
  const res = http.get(`${API}/healthz`, { headers: authHeaders() });
  check(res, {
    "healthz 200": (r) => r.status === 200,
    "healthz <100ms": (r) => r.timings.duration < 100,
  });
}

export function setup() {
  healthzOk();
  return {};
}

export default function () {
  const paths = [
    "/",
    "/api/stats",
    "/api/topology",
    "/api/presets",
    "/api/incidents/live",
    "/live/latest.json.gz",
    "/manifest.json",
    "/api/history/index",
  ];
  for (const p of paths) {
    const res = http.get(`${BASE}${p}`, { headers: authHeaders() });
    check(res, {
      [`${p} expected status`]: (r) =>
        (r.status >= 200 && r.status < 300) || r.status === 503,
    });
  }
  sleep(1);
}

export function teardown() {
  healthzOk();
}
