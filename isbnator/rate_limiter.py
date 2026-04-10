import asyncio
import time

from logorator import Logger

from .exceptions import ISBNdbRateLimitError
from .models import RateLimit


class RateLimiter:
    def __init__(self, requests_per_second: float = 1, warn_threshold: int = 100):
        self.state = RateLimit()
        self.warn_threshold = warn_threshold
        self._rps = requests_per_second
        self._last_request: float = 0
        self._lock = asyncio.Lock()

    @Logger(exclude_args=["self"])
    def update(self, daily_limit: int, used: int, remaining: int):
        self.state.daily_limit = daily_limit
        self.state.used = used
        self.state.remaining = remaining

    async def acquire(self):
        async with self._lock:
            if self.state.remaining == 0 and self.state.used > 0:
                raise ISBNdbRateLimitError("Daily API quota exhausted")

            if self.state.remaining <= self.warn_threshold and self.state.used > 0:
                Logger.note(f"ISBNdb quota low: {self.state.remaining} remaining")

            now = time.monotonic()
            elapsed = now - self._last_request
            min_interval = 1.0 / self._rps
            if elapsed < min_interval:
                await asyncio.sleep(min_interval - elapsed)

            self._last_request = time.monotonic()
