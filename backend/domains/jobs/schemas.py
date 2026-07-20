from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl


class JobPosting(BaseModel):
    """Canonical job posting shape shared by APIs and integrations."""

    id: str
    title: str
    company: str
    location: str | None = None
    description: str
    url: HttpUrl
    posted_at: datetime
    tags: list[str] = Field(default_factory=list)
