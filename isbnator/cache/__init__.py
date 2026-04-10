from .base import BaseCache
from .no_cache import NoCache
from .file_cache import FileCache
from .dynamo_cache import DynamoCache


def get_cache(
    cache_type: str = "none",
    cache_dir: str = ".isbndb_cache",
    dynamo_table: str | None = None,
    ttl_days: float = 90,
) -> BaseCache:
    match cache_type:
        case "file":
            return FileCache(cache_dir=cache_dir, ttl_days=ttl_days)
        case "dynamodb":
            if not dynamo_table:
                raise ValueError("dynamo_table is required when cache='dynamodb'")
            return DynamoCache(table_name=dynamo_table, ttl_days=ttl_days)
        case "none":
            return NoCache()
        case _:
            raise ValueError(f"Unknown cache type: {cache_type!r}. Use 'file', 'dynamodb', or 'none'.")
