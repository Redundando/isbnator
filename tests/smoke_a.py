import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

load_dotenv()

from isbnator.rate_limiter import RateLimiter
from isbnator.http import HttpClient


async def main():
    api_key = os.environ["ISBNDB_TOKEN"]
    rl = RateLimiter()
    http = HttpClient(api_key=api_key, rate_limiter=rl)

    try:
        data = await http.get("/book/9780143127550")
        print(json.dumps(data, indent=2)[:2000])
    finally:
        await http.close()


if __name__ == "__main__":
    asyncio.run(main())
