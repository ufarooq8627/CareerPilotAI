from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domains.resume.models import Resume


class ResumeRepository:
    """Persist resume ORM models without owning a transaction."""

    async def create_resume(self, resume: Resume, session: AsyncSession) -> Resume:
        """Stage a new resume and flush its server-generated values."""
        session.add(resume)
        await session.flush()
        return resume

    async def get_resume(self, resume_id: str, session: AsyncSession) -> Resume | None:
        """Fetch a resume by primary key."""
        result = await session.execute(select(Resume).where(Resume.id == resume_id))
        return result.scalar_one_or_none()

    async def list_resumes(self, session: AsyncSession) -> list[Resume]:
        """Return resumes ordered from newest to oldest."""
        result = await session.execute(select(Resume).order_by(Resume.created_at.desc()))
        return list(result.scalars())
