"""ComputePool: visitor 503-when-busy, background never blocks submit."""

from __future__ import annotations

import time

from sim.pool import ComputePool


def _slow_add(a: int, b: int, sleep_s: float = 0.35) -> int:
    time.sleep(sleep_s)
    return a + b


def test_submit_visitor_none_when_full() -> None:
    pool = ComputePool(max_workers=2)
    try:
        f1 = pool.submit_visitor(_slow_add, 1, 1, 0.4)
        f2 = pool.submit_visitor(_slow_add, 2, 2, 0.4)
        assert f1 is not None and f2 is not None
        f3 = pool.submit_visitor(_slow_add, 3, 3, 0.1)
        assert f3 is None  # both slots busy → route would answer 503
        assert f1.result(timeout=5) == 2
        assert f2.result(timeout=5) == 4
        # After free, visitor works again.
        f4 = pool.submit_visitor(_slow_add, 4, 1, 0.05)
        assert f4 is not None
        assert f4.result(timeout=5) == 5
    finally:
        pool.shutdown(wait=True)


def test_submit_background_returns_immediately() -> None:
    pool = ComputePool(max_workers=2)
    try:
        t0 = time.perf_counter()
        fut = pool.submit_background(_slow_add, 10, 5, 0.25)
        elapsed = time.perf_counter() - t0
        assert elapsed < 0.1
        assert fut.result(timeout=5) == 15
    finally:
        pool.shutdown(wait=True)
