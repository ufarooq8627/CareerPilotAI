from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile, status
from domains.resume.service import ResumeService
from domains.resume.schemas import ResumeDetail, ResumeSummary, ResumeUploadResponse
from infrastructure.database.dependencies import get_db_session
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/resumes", tags=["Resumes"])


def get_resume_service() -> ResumeService:
    """Provide the Resume Domain service for API requests."""
    return ResumeService()


@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    service: Annotated[ResumeService, Depends(get_resume_service)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    file: Annotated[UploadFile, File(...)],
) -> ResumeUploadResponse:
    """Store an uploaded PDF or DOCX resume locally."""
    return await service.upload_resume(file, session)


@router.post("/{resume_id}/extract", response_model=ResumeDetail)
async def extract_resume_text(
    resume_id: str,
    service: Annotated[ResumeService, Depends(get_resume_service)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResumeDetail:
    """Extract and persist plain text for one stored resume."""
    return await service.extract_and_store_text(resume_id, session)


@router.get("/{resume_id}", response_model=ResumeDetail)
async def get_resume(
    resume_id: str,
    service: Annotated[ResumeService, Depends(get_resume_service)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ResumeDetail:
    """Return one resume with any previously extracted text."""
    return await service.get_resume_detail(resume_id, session)


@router.get("", response_model=list[ResumeSummary])
async def list_resumes(
    service: Annotated[ResumeService, Depends(get_resume_service)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ResumeSummary]:
    """Return compact metadata for all stored resumes."""
    return await service.list_resume_summaries(session)
