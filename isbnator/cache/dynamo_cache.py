import asyncio

from dynamorator import DynamoDBStore

from .base import BaseCache


class DynamoCache(BaseCache):
    def __init__(self, table_name: str, ttl_days: float = 90):
        super().__init__(ttl_days)
        self.store = DynamoDBStore(table_name=table_name, compress=True)

    async def get(self, key: str) -> dict | None:
        return await asyncio.to_thread(self.store.get, key)

    async def put(self, key: str, data: dict) -> None:
        await asyncio.to_thread(self.store.put, key, data, self.ttl_days)

    async def batch_get(self, keys: list[str]) -> dict[str, dict]:
        return await asyncio.to_thread(self.store.batch_get, keys)
