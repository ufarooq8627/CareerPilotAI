from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.core import async_session_factory


async def get_db_session() -> AsyncIterator[AsyncSession]:
    """Yield an async database session and close it after the request."""
    session = async_session_factory()
    try:
        yield session
    finally:
        await session.close()
