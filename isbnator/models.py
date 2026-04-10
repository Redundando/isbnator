from pydantic import BaseModel, ConfigDict


class Book(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str | None = None
    title_long: str | None = None
    isbn: str | None = None
    isbn13: str | None = None
    authors: list[str] = []
    publisher: str | None = None
    date_published: str | None = None
    binding: str | None = None
    pages: int | None = None
    dimensions: str | None = None
    image: str | None = None
    language: str | None = None
    edition: str | None = None
    subjects: list[str] = []
    synopsis: str | None = None
    msrp: float | None = None


class BooksResponse(BaseModel):
    total: int = 0
    books: list[Book] = []


class QueryResult(BaseModel):
    status: str  # "success" | "not_found" | "error"
    books: list[Book] = []
    from_cache: bool = False
    error: str | None = None
    data: dict | None = None


class RateLimit(BaseModel):
    daily_limit: int = 5000
    used: int = 0
    remaining: int = 5000


class SearchQuery(BaseModel):
    title: str
    author: str | None = None
