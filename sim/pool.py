"""Process-wide Snowdrift compute pool (contracts/components.md 7.3, openapi.yaml)."""

from __future__ import annotations

import threading
from collections import deque
from concurrent.futures import Future, ProcessPoolExecutor
from typing import Any, Callable


class ComputePool:
    """Two worker processes: visitor closures on both; background uses at most one.

    Created by api/main.py startup and re-created at the Prague date rollover.
    """

    def __init__(self, max_workers: int = 2) -> None:
        if max_workers < 1:
            raise ValueError("max_workers must be >= 1")
        self._max = max_workers
        self._executor = ProcessPoolExecutor(max_workers=max_workers)
        self._lock = threading.Lock()
        self._visitor_inflight = 0
        self._background_running = 0
        self._bg_queue: deque[tuple[Future, Callable[..., Any], tuple[Any, ...]]] = deque()
        self._closed = False

    def submit_visitor(self, fn: Callable[..., Any], *args: Any) -> Future | None:
        """Run a visitor closure. None when both slots are busy → route answers 503."""
        with self._lock:
            if self._closed:
                return None
            busy = self._visitor_inflight + self._background_running
            if busy >= self._max:
                return None
            self._visitor_inflight += 1
            fut = self._executor.submit(fn, *args)
            fut.add_done_callback(self._visitor_done)
            return fut

    def submit_background(self, fn: Callable[..., Any], *args: Any) -> Future:
        """Return a Future at once; background work uses at most 1 of the 2 slots."""
        result: Future = Future()
        with self._lock:
            if self._closed:
                raise RuntimeError("ComputePool is closed")
            self._bg_queue.append((result, fn, args))
            self._pump_background_locked()
        return result

    def _pump_background_locked(self) -> None:
        """Start at most one background job when a worker slot is free."""
        if self._background_running >= 1:
            return
        if not self._bg_queue:
            return
        if self._visitor_inflight + self._background_running >= self._max:
            return
        outer, fn, args = self._bg_queue.popleft()
        self._background_running += 1
        inner = self._executor.submit(fn, *args)

        def _done(fut: Future) -> None:
            try:
                if fut.cancelled():
                    outer.cancel()
                else:
                    exc = fut.exception()
                    if exc is not None:
                        outer.set_exception(exc)
                    else:
                        outer.set_result(fut.result())
            finally:
                with self._lock:
                    self._background_running = max(0, self._background_running - 1)
                    self._pump_background_locked()

        inner.add_done_callback(_done)

    def _visitor_done(self, _fut: Future) -> None:
        with self._lock:
            self._visitor_inflight = max(0, self._visitor_inflight - 1)
            self._pump_background_locked()

    def shutdown(self, wait: bool = True) -> None:
        with self._lock:
            self._closed = True
            while self._bg_queue:
                outer, _fn, _args = self._bg_queue.popleft()
                outer.cancel()
        self._executor.shutdown(wait=wait, cancel_futures=False)

    def __enter__(self) -> "ComputePool":
        return self

    def __exit__(self, *exc: object) -> None:
        self.shutdown(wait=True)


# ONE pool for the process; api/main.py assigns ComputePool() at startup / rollover.
POOL: ComputePool | None = None
