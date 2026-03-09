from fastapi import HTTPException, Security, Depends
from fastapi.security import APIKeyHeader
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import secrets
import string

from app.models.db import Business, get_db

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=True)


async def get_current_business(
    api_key: str = Security(API_KEY_HEADER),
    db: AsyncSession = Depends(get_db),
) -> Business:
    """Validate API key and return the business."""
    result = await db.execute(
        select(Business).where(
            Business.api_key == api_key,
            Business.is_active == True,
        )
    )
    business = result.scalar_one_or_none()
    if not business:
        raise HTTPException(status_code=401, detail="Invalid or inactive API key.")
    return business


def generate_api_key() -> str:
    """Generate a secure random API key."""
    alphabet = string.ascii_letters + string.digits
    return "biz_" + "".join(secrets.choice(alphabet) for _ in range(48))
