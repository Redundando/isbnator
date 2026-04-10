import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

load_dotenv()

from isbnator.client import ISBNdbClient
from isbnator.models import SearchQuery


async def main():
    async with ISBNdbClient(cache="file", cache_dir=".test_cache") as client:
        queries = [
            SearchQuery(title="The Great Gatsby", author="F. Scott Fitzgerald"),
            SearchQuery(title="1984", author="George Orwell"),
            SearchQuery(title="xyznonexistent12345"),
            SearchQuery(title="Dune", author="Frank Herbert"),
            SearchQuery(title="Brave New World", author="Aldous Huxley"),
        ]

        # First run — all miss cache
        print("=== Run 1 (cold) ===")
        results = await client.batch_search(queries)
        for q, r in zip(queries, results):
            print(f"  {q.title}: status={r.status}, books={len(r.books)}, cached={r.from_cache}")

        # Second run — all should hit cache
        print("\n=== Run 2 (warm) ===")
        results = await client.batch_search(queries)
        for q, r in zip(queries, results):
            print(f"  {q.title}: status={r.status}, books={len(r.books)}, cached={r.from_cache}")

    import shutil
    shutil.rmtree(".test_cache", ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(main())
