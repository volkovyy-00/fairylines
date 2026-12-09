"""Exact Cache-Control strings from contracts/cache-headers.md."""

from __future__ import annotations

NO_STORE = "no-store"
LIVE = "public, s-maxage=5, stale-while-revalidate=10"
S10 = "public, s-maxage=10"
S30 = "public, s-maxage=30"
S60 = "public, s-maxage=60"
S300 = "public, s-maxage=300"
S3600 = "public, s-maxage=3600"
HISTORY = "public, s-maxage=60, stale-while-revalidate=60"
PRESETS = "public, s-maxage=300"
TOPOLOGY = "public, s-maxage=3600"
CHUNK_PAST = "public, max-age=31536000, immutable"
CHUNK_TODAY_CLOSED = "public, max-age=300"
CHUNK_OPEN = "public, s-maxage=10"
