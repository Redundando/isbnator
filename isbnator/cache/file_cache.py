import json
import time
from pathlib import Path

from .base import BaseCache


class FileCache(BaseCache):
    def __init__(self, cache_dir: str = ".isbndb_cache", ttl_days: float = 90):
        super().__init__(ttl_days)
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        return self.cache_dir / f"{key}.json"

    async def get(self, key: str) -> dict | None:
        path = self._path(key)
        if not path.exists():
            return None
        try:
            entry = json.loads(path.read_text())
            if time.time() > entry.get("ttl_expires", 0):
                path.unlink(missing_ok=True)
                return None
            return entry.get("data")
        except (json.JSONDecodeError, OSError):
            return None

    async def put(self, key: str, data: dict) -> None:
        now = time.time()
        entry = {
            "cached_at": now,
            "ttl_expires": now + self.ttl_days * 86400,
            "data": data,
        }
        try:
            self._path(key).write_text(json.dumps(entry))
        except OSError:
            pass

    async def batch_get(self, keys: list[str]) -> dict[str, dict]:
        results = {}
        for key in keys:
            data = await self.get(key)
            if data is not None:
                results[key] = data
        return results
