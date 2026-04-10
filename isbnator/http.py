import asyncio
import random

import httpx
from logorator import Logger

from .exceptions import ISBNdbAPIError
from .rate_limiter import RateLimiter

BASE_URL = "https://api2.isbndb.com"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class HttpClient:
    def __init__(
        self,
        api_key: str,
        rate_limiter: RateLimiter,
        request_timeout: float = 30,
        max_retries: int = 3,
    ):
        self._rate_limiter = rate_limiter
        self._max_retries = max_retries
        self._client = httpx.AsyncClient(
            base_url=BASE_URL,
            headers={"Authorization": api_key},
            timeout=request_timeout,
        )

    @Logger(exclude_args=["self"])
    async def get(self, path: str, params: dict | None = None) -> dict:
        last_exc: Exception | None = None

        for attempt in range(self._max_retries + 1):
            await self._rate_limiter.acquire()
            try:
                resp = await self._client.get(path, params=params)

                if resp.status_code == 200:
                    return resp.json()

                if resp.status_code in RETRYABLE_STATUS:
                    retry_after = float(resp.headers.get("Retry-After", 0))
                    delay = max(retry_after, (2 ** attempt) + random.uniform(0, 1))
                    Logger.note(f"HTTP {resp.status_code}, retry {attempt + 1}/{self._max_retries} in {delay:.1f}s")
                    await asyncio.sleep(delay)
                    last_exc = ISBNdbAPIError(resp.status_code, resp.text)
                    continue

                raise ISBNdbAPIError(resp.status_code, resp.text)

            except (httpx.ConnectError, httpx.TimeoutException) as e:
                delay = (2 ** attempt) + random.uniform(0, 1)
                Logger.note(f"{type(e).__name__}, retry {attempt + 1}/{self._max_retries} in {delay:.1f}s")
                await asyncio.sleep(delay)
                last_exc = e

        raise last_exc or ISBNdbAPIError(0, "Request failed after all retries")

    async def close(self):
        await self._client.aclose()
