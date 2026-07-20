from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from common.logging.logger import get_logger
from domains.resume.exceptions import (
    ExtractionError,
    FileNotFoundOnDiskError,
    ResumeNotFoundError,
    UnsupportedFormatError,
)
from domains.resume.models import Resume
from domains.resume.repository import ResumeRepository
from domains.resume.schemas import ResumeDetail, ResumeSummary, ResumeUploadResponse
from infrastructure.storage.local import LocalStorageProvider
from integrations.resume_parser.factory import get_parser

logger = get_logger("domains.resume.service")
_SUPPORTED_EXTENSIONS = frozenset({".pdf", ".docx"})


class ResumeService:
    """Service layer owns transaction boundaries."""

    def __init__(
        self,
        repository: ResumeRepository | None = None,
        storage: LocalStorageProvider | None = None,
    ) -> None:
        self._repository = repository or ResumeRepository()
        self._storage = storage or LocalStorageProvider()

    async def upload_resume(
        self,
        upload: UploadFile,
        session: AsyncSession,
    ) -> ResumeUploadResponse:
        """Store a PDF or DOCX upload and persist its metadata."""
        filename = upload.filename or "resume"
        extension = Path(filename).suffix.lower()
        if extension not in _SUPPORTED_EXTENSIONS:
            raise UnsupportedFormatError(extension)

        try:
            file_content = await upload.read()
            file_path = await self._storage.save_file(filename, file_content)
            resume = Resume(
                id=uuid4().hex,
                filename=filename,
                file_path=file_path,
            )
            await self._repository.create_resume(resume, session)
            await session.commit()
        except Exception:
            await session.rollback()
            logger.warning("resume_upload_rollback", extra={"filename": filename}, exc_info=True)
            raise

        return ResumeUploadResponse.model_validate(resume)

    async def extract_and_store_text(
        self,
        resume_id: str,
        session: AsyncSession,
    ) -> ResumeDetail:
        """Extract raw text from a stored resume and save it on the record."""
        resume = await self._get_resume_or_raise(resume_id, session)
        full_file_path = self._storage.resolve_file_path(resume.file_path)
        if not full_file_path.is_file():
            raise FileNotFoundOnDiskError(resume.file_path)

        extension = Path(resume.file_path).suffix.lower()
        logger.info(
            "resume_text_extraction_started",
            extra={"resume_id": resume.id, "filename": resume.filename, "format": extension},
        )

        try:
            parser = get_parser(extension)
            extracted_text = await parser.parse(str(full_file_path))
            resume.extracted_text = extracted_text
            await session.commit()
        except (ExtractionError, UnsupportedFormatError) as error:
            await session.rollback()
            logger.warning(
                "resume_text_extraction_failed",
                extra={"resume_id": resume.id, "error": str(error)},
            )
            raise
        except Exception as error:
            await session.rollback()
            logger.warning(
                "resume_text_extraction_failed",
                extra={"resume_id": resume.id, "error": str(error)},
                exc_info=True,
            )
            raise ExtractionError(resume.filename) from error

        logger.info(
            "resume_text_extraction_succeeded",
            extra={"resume_id": resume.id, "chars": len(extracted_text)},
        )
        return self._to_detail(resume)

    async def get_resume_detail(self, resume_id: str, session: AsyncSession) -> ResumeDetail:
        """Return one resume with any previously extracted text."""
        resume = await self._get_resume_or_raise(resume_id, session)
        return self._to_detail(resume)

    async def list_resume_summaries(self, session: AsyncSession) -> list[ResumeSummary]:
        """Return metadata-only summaries for stored resumes."""
        resumes = await self._repository.list_resumes(session)
        return [self._to_summary(resume) for resume in resumes]

    async def _get_resume_or_raise(self, resume_id: str, session: AsyncSession) -> Resume:
        resume = await self._repository.get_resume(resume_id, session)
        if resume is None:
            raise ResumeNotFoundError(resume_id)
        return resume

    @staticmethod
    def _to_detail(resume: Resume) -> ResumeDetail:
        return ResumeDetail.model_validate(resume)

    @staticmethod
    def _to_summary(resume: Resume) -> ResumeSummary:
        return ResumeSummary(
            id=resume.id,
            filename=resume.filename,
            file_type=Path(resume.filename).suffix.lower().lstrip("."),
            created_at=resume.created_at,
        )
