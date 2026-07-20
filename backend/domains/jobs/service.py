from time import perf_counter
from typing import Protocol

from common.logging.logger import get_logger
from domains.jobs.models import Job
from domains.jobs.repository import JobRepository
from domains.jobs.schemas import JobPosting
from integrations.remoteok.client import RemoteOKClient
from integrations.remoteok.exceptions import RemoteOKError
from integrations.remoteok.parser import RemoteOKParser
from sqlalchemy.ext.asyncio import AsyncSession


logger = get_logger("domains.jobs.service")


class JobSourceClient(Protocol):
    """Minimal contract required from a job-source integration."""

    async def fetch_jobs(self, query: str, limit: int) -> object:
        """Fetch a provider's raw job payload."""


class JobService:
    """Coordinate job-source retrieval, parsing, and domain-level search rules."""

    def __init__(
        self,
        client: JobSourceClient | None = None,
        parser: RemoteOKParser | None = None,
        repository: JobRepository | None = None,
    ) -> None:
        self._client = client or RemoteOKClient()
        self._parser = parser or RemoteOKParser()
        self.repository = repository or JobRepository()

    async def search_jobs(
        self,
        query: str,
        session: AsyncSession,
        limit: int,
    ) -> list[JobPosting]:
        """Return valid RemoteOK jobs matching the requested title or tags."""
        started_at = perf_counter()
        logger.info("job_search_requested", extra={"query": query, "limit": limit})

        try:
            payload = await self._client.fetch_jobs(query=query, limit=limit)
            jobs = self._parser.parse_jobs(payload)
            matching_jobs = self._filter_jobs(jobs, query)
            results = matching_jobs[:limit]
        except RemoteOKError:
            elapsed_ms = round((perf_counter() - started_at) * 1000, 2)
            logger.warning(
                "job_search_failed",
                extra={"query": query, "duration_ms": elapsed_ms},
            )
            raise
        except Exception:
            elapsed_ms = round((perf_counter() - started_at) * 1000, 2)
            logger.exception(
                "job_search_unexpected_failure",
                extra={"query": query, "duration_ms": elapsed_ms},
            )
            raise

        logger.info("jobs_fetched", extra={"query": query, "job_count": len(results)})
        await self._persist_jobs(results, session)

        elapsed_ms = round((perf_counter() - started_at) * 1000, 2)
        logger.info(
            "job_search_completed",
            extra={
                "query": query,
                "returned_jobs": len(results),
                "duration_ms": elapsed_ms,
            },
        )
        return results

    @staticmethod
    def _filter_jobs(jobs: list[JobPosting], query: str) -> list[JobPosting]:
        normalized_query = query.strip().casefold()
        if not normalized_query:
            return jobs

        return [
            job
            for job in jobs
            if normalized_query in job.title.casefold()
            or any(normalized_query in tag.casefold() for tag in job.tags)
        ]

    async def _persist_jobs(
        self,
        job_postings: list[JobPosting],
        session: AsyncSession,
    ) -> None:
        job_models = [self._to_job_model(job_posting) for job_posting in job_postings]

        try:
            persisted_jobs = await self.repository.upsert_jobs(job_models, session)
            await session.commit()
            logger.info("jobs_persisted", extra={"job_count": len(persisted_jobs)})
        except Exception:
            await session.rollback()
            logger.warning(
                "db_rollback",
                extra={"job_count": len(job_models)},
                exc_info=True,
            )

    @staticmethod
    def _to_job_model(job_posting: JobPosting) -> Job:
        return Job(
            id=job_posting.id,
            title=job_posting.title,
            company=job_posting.company,
            location=job_posting.location,
            description=job_posting.description,
            url=str(job_posting.url),
            posted_at=job_posting.posted_at,
            tags=list(job_posting.tags),
        )
