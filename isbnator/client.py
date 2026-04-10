import asyncio
import os
from collections.abc import Callable

from logorator import Logger

from .cache import get_cache
from .cache.base import BaseCache
from .exceptions import ISBNdbConfigError
from .http import HttpClient
from .models import Book, BooksResponse, QueryResult, RateLimit, SearchQuery
from .rate_limiter import RateLimiter


class ISBNdbClient:
    def __init__(
        self,
        api_key: str | None = None,
        cache: str = "none",
        cache_dir: str = ".isbndb_cache",
        dynamo_table: str | None = None,
        cache_ttl_days: float = 90,
        max_concurrent: int = 5,
        max_retries: int = 3,
        requests_per_second: float = 1,
        request_timeout: float = 30,
        rate_limit_warn_threshold: int = 100,
    ):
        key = api_key or os.environ.get("ISBNDB_TOKEN")
        if not key:
            raise ISBNdbConfigError("API key required: pass api_key or set ISBNDB_TOKEN env var")

        self._cache: BaseCache = get_cache(cache, cache_dir=cache_dir, dynamo_table=dynamo_table, ttl_days=cache_ttl_days)
        self._rate_limiter = RateLimiter(requests_per_second=requests_per_second, warn_threshold=rate_limit_warn_threshold)
        self._http = HttpClient(api_key=key, rate_limiter=self._rate_limiter, request_timeout=request_timeout, max_retries=max_retries)
        self._semaphore = asyncio.Semaphore(max_concurrent)

    @property
    def rate_limit(self) -> RateLimit:
        return self._rate_limiter.state

    async def _cached_get(self, endpoint: str, params: dict | None = None) -> QueryResult:
        cache_key = BaseCache.make_key(endpoint, params)
        cached = await self._cache.get(cache_key)
        if cached is not None:
            cached["from_cache"] = True
            return QueryResult.model_validate(cached)

        data = await self._http.get(endpoint, params=params)
        books_raw = data.get("books") or data.get("data") or ([data["book"]] if "book" in data else [])
        books = [Book.model_validate(b) for b in books_raw]
        status = "success" if books else "not_found"

        result = QueryResult(status=status, books=books, data=data)
        await self._cache.put(cache_key, result.model_dump())
        return result

    @Logger(exclude_args=["self"])
    async def book(self, isbn: str) -> QueryResult:
        return await self._cached_get(f"/book/{isbn}")

    @Logger(exclude_args=["self"])
    async def books(self, query: str, column: str | None = None, page: int = 1, page_size: int = 20) -> QueryResult:
        params = {"page": page, "pageSize": page_size}
        if column:
            params["column"] = column
        return await self._cached_get(f"/books/{query}", params)

    @Logger(exclude_args=["self"])
    async def author(self, name: str) -> QueryResult:
        return await self._cached_get(f"/author/{name}")

    @Logger(exclude_args=["self"])
    async def publisher(self, name: str) -> QueryResult:
        return await self._cached_get(f"/publisher/{name}")

    @Logger(exclude_args=["self"])
    async def search(self, **kwargs) -> QueryResult:
        params = {k: v for k, v in kwargs.items() if v is not None}
        return await self._cached_get("/search/books", params)

    @Logger(exclude_args=["self"])
    async def batch_search(self, queries: list[SearchQuery], on_progress: Callable[[dict], None] | None = None) -> list[QueryResult]:
        keys_and_params = []
        for q in queries:
            params = {"text": q.title}
            if q.author:
                params["author"] = q.author
            cache_key = BaseCache.make_key("/search/books", params)
            keys_and_params.append((cache_key, params))

        all_keys = [k for k, _ in keys_and_params]
        cached = await self._cache.batch_get(all_keys)

        results: dict[str, QueryResult] = {}
        for key, data in cached.items():
            data["from_cache"] = True
            results[key] = QueryResult.model_validate(data)

        total = len(queries)
        key_to_query = {k: q for (k, _), q in zip(keys_and_params, queries)}

        if on_progress:
            on_progress({"event": "batch_cache_checked", "total": total, "cached": len(cached), "to_fetch": total - len(cached)})

        completed = 0
        for key in cached:
            completed += 1
            if on_progress:
                r = results[key]
                on_progress({"event": "query_complete", "completed": completed, "total": total, "query": key_to_query[key], "status": r.status, "from_cache": True, "books": len(r.books)})

        async def _fetch(key: str, params: dict):
            nonlocal completed
            async with self._semaphore:
                try:
                    result = await self._cached_get("/search/books", params)
                    results[key] = result
                except Exception as e:
                    results[key] = QueryResult(status="error", error=str(e))
                completed += 1
                if on_progress:
                    r = results[key]
                    on_progress({"event": "query_complete", "completed": completed, "total": total, "query": key_to_query[key], "status": r.status, "from_cache": False, "books": len(r.books)})

        tasks = [_fetch(k, p) for k, p in keys_and_params if k not in cached]
        await asyncio.gather(*tasks)

        return [results[k] for k, _ in keys_and_params]

    @Logger(exclude_args=["self"])
    async def quota(self) -> RateLimit:
        data = await self._http.get("/stats")
        self._rate_limiter.update(
            daily_limit=data.get("daily_limit", 5000),
            used=data.get("used", 0),
            remaining=data.get("remaining", 5000),
        )
        return self._rate_limiter.state

    async def close(self):
        await self._http.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        await self.close()
