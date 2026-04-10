import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

load_dotenv()

from isbnator.client import ISBNdbClient


async def main():
    async with ISBNdbClient(cache="file", cache_dir=".test_cache") as client:
        # 1) Book by ISBN — first call hits API
        r = await client.book("9780143127550")
        print(f"book: {r.books[0].title}, from_cache={r.from_cache}")

        # 2) Same call — should come from cache
        r = await client.book("9780143127550")
        print(f"book (cached): {r.books[0].title}, from_cache={r.from_cache}")

        # 3) Books search
        r = await client.books("Gatsby", column="title")
        print(f"books search: {len(r.books)} results, status={r.status}")

        # 4) Multi-field search
        r = await client.search(text="1984", author="Orwell")
        print(f"search: {len(r.books)} results, status={r.status}")

        # 5) Quota
        q = await client.quota()
        print(f"quota: used={q.used}, remaining={q.remaining}, daily_limit={q.daily_limit}")

    # cleanup
    import shutil
    shutil.rmtree(".test_cache", ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(main())
