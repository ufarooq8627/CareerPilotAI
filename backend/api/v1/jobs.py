from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from domains.jobs.service import JobService
from domains.jobs.schemas import JobPosting
from infrastructure.database.dependencies import get_db_session


router = APIRouter(prefix="/jobs", tags=["Jobs"])


def get_job_service() -> JobService:
    """Provide the job-search service for API requests."""
    return JobService()


@router.get("/search", response_model=list[JobPosting])
async def search_jobs(
    service: Annotated[JobService, Depends(get_job_service)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    query: str = "",
    limit: int = Query(default=10, ge=1, le=100),
) -> list[JobPosting]:
    """Search jobs through the configured job-source integration."""
    return await service.search_jobs(query=query, session=session, limit=limit)
