"""A small in-process sliding-window rate limiter.

Used where abuse is cheap and harmful, such as checking API keys: without a
limit, anyone with an account could test a list of stolen keys through us.
Counts live in this process, so with several server instances each one counts
separately; move this to Redis before scaling out.
"""

import time
from collections import deque
from threading import Lock
from typing import Callable, Hashable

from app.core.exceptions import RateLimitError


class SlidingWindowLimiter:
    def __init__(self, limit: int, window_seconds: float, clock: Callable[[], float] = time.monotonic):
        self.limit = limit
        self.window = window_seconds
        self._clock = clock
        self._hits: dict[Hashable, deque[float]] = {}
        self._lock = Lock()

    def hit(self, key: Hashable, *, message: str = "Too many attempts") -> None:
        now = self._clock()
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                wait = int(self.window - (now - hits[0])) + 1
                raise RateLimitError(message, f"Try again in {wait} seconds")
            hits.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
