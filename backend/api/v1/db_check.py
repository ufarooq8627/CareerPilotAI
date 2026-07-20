from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.dependencies import get_db_session


router = APIRouter(tags=["Database"])


@router.get("/db-test")
async def database_test(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, str]:
    """Verify that the async database engine and session are usable."""
    await session.execute(text("SELECT 1"))
    return {"status": "connected"}
