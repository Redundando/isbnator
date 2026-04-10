from .base import BaseCache


class NoCache(BaseCache):
    def __init__(self):
        super().__init__()

    async def get(self, key: str) -> dict | None:
        return None

    async def put(self, key: str, data: dict) -> None:
        pass

    async def batch_get(self, keys: list[str]) -> dict[str, dict]:
        return {}
