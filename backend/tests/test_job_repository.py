import asyncio
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from domains.jobs.models import Job
from domains.jobs.repository import JobRepository
from infrastructure.database.core import Base


def test_repository_upserts_without_duplicate_primary_keys() -> None:
    async def scenario() -> None:
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        session_factory = async_sessionmaker(engine, expire_on_commit=False)

        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        repository = JobRepository()
        async with session_factory() as session:
            await repository.upsert_jobs(
                [
                    Job(
                        id="job-1",
                        title="Python Engineer",
                        company="Original Co",
                        location="Remote",
                        description="Original description",
                        url="https://example.com/jobs/1",
                        posted_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
                        tags=["python"],
                    )
                ],
                session,
            )
            await session.commit()

        async with session_factory() as session:
            await repository.upsert_jobs(
                [
                    Job(
                        id="job-1",
                        title="Senior Python Engineer",
                        company="Updated Co",
                        location=None,
                        description="Updated description",
                        url="https://example.com/jobs/1",
                        posted_at=datetime(2026, 1, 2, tzinfo=timezone.utc),
                        tags=["python", "fastapi"],
                    )
                ],
                session,
            )
            await session.commit()

        async with session_factory() as session:
            result = await session.execute(select(Job).where(Job.id == "job-1"))
            stored_jobs = list(result.scalars())

        assert len(stored_jobs) == 1
        assert stored_jobs[0].title == "Senior Python Engineer"
        assert stored_jobs[0].company == "Updated Co"
        assert stored_jobs[0].tags == ["python", "fastapi"]

        await engine.dispose()

    asyncio.run(scenario())
