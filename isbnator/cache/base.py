import hashlib
import json
from abc import ABC, abstractmethod


class BaseCache(ABC):
    def __init__(self, ttl_days: float = 90):
        self.ttl_days = ttl_days

    @staticmethod
    def make_key(endpoint: str, params: dict | None = None) -> str:
        raw = json.dumps({"endpoint": endpoint, **(params or {})}, sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()

    @abstractmethod
    async def get(self, key: str) -> dict | None: ...

    @abstractmethod
    async def put(self, key: str, data: dict) -> None: ...

    @abstractmethod
    async def batch_get(self, keys: list[str]) -> dict[str, dict]: ...
