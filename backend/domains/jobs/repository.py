from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domains.jobs.models import Job


class JobRepository:
    """Persist job ORM models without owning the transaction boundary."""

    async def upsert_jobs(self, jobs: list[Job], session: AsyncSession) -> list[Job]:
        """Insert new jobs and update existing jobs in the supplied session."""
        jobs_by_id = {job.id: job for job in jobs}
        jobs_to_upsert = list(jobs_by_id.values())
        if not jobs_to_upsert:
            return []

        job_ids = list(jobs_by_id)
        result = await session.execute(select(Job).where(Job.id.in_(job_ids)))
        existing_by_id = {job.id: job for job in result.scalars()}
        persisted_jobs: list[Job] = []

        for job in jobs_to_upsert:
            existing_job = existing_by_id.get(job.id)
            if existing_job is None:
                session.add(job)
                persisted_jobs.append(job)
                continue

            # Replace this per-instance update with a dialect-aware bulk merge for larger batches.
            existing_job.title = job.title
            existing_job.company = job.company
            existing_job.location = job.location
            existing_job.description = job.description
            existing_job.url = job.url
            existing_job.posted_at = job.posted_at
            existing_job.tags = list(job.tags)
            persisted_jobs.append(existing_job)

        return persisted_jobs
