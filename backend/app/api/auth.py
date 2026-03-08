from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid
from datetime import datetime

from app.core.auth import generate_api_key, get_current_business
from app.models.db import Business, get_db

router = APIRouter()


class RegisterRequest(BaseModel):
    name:  str = Field(..., min_length=2, max_length=255, example="Acme Corp")
    email: str = Field(..., example="founder@acme.com")


class RegisterResponse(BaseModel):
    business_id: str
    name:        str
    api_key:     str
    message:     str


@router.post("/register", response_model=RegisterResponse, summary="Register and get your API key")
async def register(
    req: RegisterRequest,
    db:  AsyncSession = Depends(get_db),
):
    """
    Register your business to receive an API key.

    **Store the API key securely — it is shown only once.**
    Pass it as the `X-API-Key` header in all subsequent requests.
    """
    api_key  = generate_api_key()
    business = Business(
        id=uuid.uuid4(),
        name=req.name,
        email=req.email,
        api_key=api_key,
        plan="starter",
        created_at=datetime.utcnow(),
    )
    db.add(business)
    await db.commit()

    return RegisterResponse(
        business_id=str(business.id),
        name=business.name,
        api_key=api_key,
        message="Registration successful! Store your API key securely.",
    )


@router.get("/me", summary="Get your business info")
async def get_me(business: Business = Depends(get_current_business)):
    return {
        "id":         str(business.id),
        "name":       business.name,
        "email":      business.email,
        "plan":       business.plan,
        "created_at": business.created_at.isoformat(),
    }