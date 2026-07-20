import asyncio
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from api.v1.jobs import get_job_service
from app.main import app
from domains.jobs.models import Job
from domains.jobs.schemas import JobPosting
from domains.jobs.service import JobService
from integrations.remoteok.exceptions import (
    RemoteOKAPIError,
    RemoteOKRateLimit,
    RemoteOKTimeout,
)


RAW_JOBS = [
    {
        "id": "python-role",
        "position": "Platform Engineer",
        "company": "Example",
        "description": "Build platform services.",
        "url": "https://example.com/jobs/platform",
        "epoch": 1_700_000_000,
        "tags": ["Python", "FastAPI"],
    },
    {
        "id": "data-role",
        "position": "Data Scientist",
        "company": "Example",
        "description": "Analyze data.",
        "url": "https://example.com/jobs/data",
        "epoch": 1_700_000_001,
        "tags": ["Machine Learning"],
    },
]


class StubRemoteOKClient:
    def __init__(self, payload: object) -> None:
        self.payload = payload
        self.calls: list[tuple[str, int]] = []

    async def fetch_jobs(self, query: str, limit: int) -> object:
        self.calls.append((query, limit))
        return self.payload


class StubSession:
    def __init__(self) -> None:
        self.commit_calls = 0
        self.rollback_calls = 0

    async def commit(self) -> None:
        self.commit_calls += 1

    async def rollback(self) -> None:
        self.rollback_calls += 1


class StubJobRepository:
    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail
        self.persisted_jobs: list[Job] = []

    async def upsert_jobs(self, jobs: list[Job], session: StubSession) -> list[Job]:
        if self.should_fail:
            raise RuntimeError("database write failed")

        self.persisted_jobs = jobs
        return jobs


def test_service_filters_title_and_tags_before_limiting() -> None:
    client = StubRemoteOKClient(RAW_JOBS)
    repository = StubJobRepository()
    session = StubSession()
    service = JobService(client=client, repository=repository)

    matching_jobs = asyncio.run(
        service.search_jobs(query="pYtHoN", session=session, limit=1)
    )

    assert [job.id for job in matching_jobs] == ["python-role"]
    assert client.calls == [("pYtHoN", 1)]
    assert [job.id for job in repository.persisted_jobs] == ["python-role"]
    assert session.commit_calls == 1


def test_service_returns_all_valid_jobs_for_empty_query() -> None:
    session = StubSession()
    service = JobService(
        client=StubRemoteOKClient(RAW_JOBS),
        repository=StubJobRepository(),
    )

    jobs = asyncio.run(service.search_jobs(query="   ", session=session, limit=10))

    assert [job.id for job in jobs] == ["python-role", "data-role"]


def test_service_returns_jobs_when_persistence_rolls_back() -> None:
    session = StubSession()
    service = JobService(
        client=StubRemoteOKClient(RAW_JOBS),
        repository=StubJobRepository(should_fail=True),
    )

    jobs = asyncio.run(service.search_jobs(query="python", session=session, limit=10))

    assert [job.id for job in jobs] == ["python-role"]
    assert session.commit_calls == 0
    assert session.rollback_calls == 1


class StubJobService:
    def __init__(self, result: list[JobPosting] | Exception) -> None:
        self.result = result

    async def search_jobs(
        self,
        query: str,
        session: object,
        limit: int,
    ) -> list[JobPosting]:
        if isinstance(self.result, Exception):
            raise self.result
        return self.result[:limit]


def test_api_returns_existing_job_posting_response_shape() -> None:
    job = JobPosting(
        id="job-1",
        title="Data Scientist",
        company="Example",
        description="Analyze data.",
        url="https://example.com/jobs/data-scientist",
        posted_at=datetime.now(timezone.utc),
        tags=["data"],
    )
    app.dependency_overrides[get_job_service] = lambda: StubJobService([job])

    try:
        response = TestClient(app).get("/api/v1/jobs/search?query=data&limit=1")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()[0]["id"] == "job-1"
    assert response.json()[0]["tags"] == ["data"]


def test_api_maps_remoteok_errors_to_gateway_statuses() -> None:
    cases: list[tuple[Exception, int]] = [
        (RemoteOKTimeout("timeout"), 503),
        (RemoteOKRateLimit("rate limited"), 429),
        (RemoteOKAPIError("bad response"), 502),
    ]

    client = TestClient(app)
    for error, expected_status in cases:
        app.dependency_overrides[get_job_service] = lambda error=error: StubJobService(error)
        try:
            response = client.get("/api/v1/jobs/search")
        finally:
            app.dependency_overrides.clear()

        assert response.status_code == expected_status
