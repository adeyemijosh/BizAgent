from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Literal, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid
from datetime import datetime

from app.core.auth import get_current_business
from app.models.db import Business, Datasource, get_db
from app.services.connector import get_schema

router = APIRouter()


class DatasourceCreate(BaseModel):
    name:   str     = Field(..., example="My Shopify Store")
    type:   Literal["postgres", "mysql", "shopify", "stripe"]
    config: dict    = Field(..., description="Connection credentials — see docs for each type")


class DatasourceResponse(BaseModel):
    id:          str
    name:        str
    type:        str
    is_active:   bool
    created_at:  str
    last_synced: Optional[str]


@router.post("/", response_model=DatasourceResponse, summary="Connect a datasource")
async def create_datasource(
    req:      DatasourceCreate,
    business: Business     = Depends(get_current_business),
    db:       AsyncSession = Depends(get_db),
):
    """
    Connect a data source to your BizAgent.

    **PostgreSQL / MySQL config:**
    ```json
    {"host": "...", "port": 5432, "database": "mydb", "user": "readonly", "password": "..."}
    ```

    **Shopify config:**
    ```json
    {"shop": "mystore.myshopify.com", "access_token": "shpat_..."}
    ```

    **Stripe config:**
    ```json
    {"secret_key": "sk_live_..."}
    ```

    Always use **read-only** database credentials.
    """
    ds = Datasource(
        id=uuid.uuid4(),
        business_id=business.id,
        name=req.name,
        type=req.type,
        config=req.config,
        created_at=datetime.utcnow(),
    )
    db.add(ds)
    await db.commit()
    await db.refresh(ds)

    return DatasourceResponse(
        id=str(ds.id), name=ds.name, type=ds.type,
        is_active=ds.is_active,
        created_at=ds.created_at.isoformat(),
        last_synced=None,
    )


@router.get("/", summary="List connected datasources")
async def list_datasources(
    business: Business     = Depends(get_current_business),
    db:       AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Datasource).where(
            Datasource.business_id == business.id,
            Datasource.is_active   == True,
        )
    )
    return [
        DatasourceResponse(
            id=str(ds.id), name=ds.name, type=ds.type,
            is_active=ds.is_active,
            created_at=ds.created_at.isoformat(),
            last_synced=ds.last_synced.isoformat() if ds.last_synced else None,
        )
        for ds in result.scalars().all()
    ]


@router.get("/{datasource_id}/test", summary="Test a datasource connection")
async def test_datasource(
    datasource_id: str,
    business:      Business     = Depends(get_current_business),
    db:            AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Datasource).where(
            Datasource.id          == datasource_id,
            Datasource.business_id == business.id,
        )
    )
    ds = result.scalar_one_or_none()
    if not ds:
        raise HTTPException(status_code=404, detail="Datasource not found.")
    try:
        schema = await get_schema(ds)
        return {"status": "connected", "schema_preview": schema[:600]}
    except Exception as e:
        return {"status": "error", "detail": str(e)}


@router.delete("/{datasource_id}", summary="Disconnect a datasource")
async def delete_datasource(
    datasource_id: str,
    business:      Business     = Depends(get_current_business),
    db:            AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Datasource).where(
            Datasource.id          == datasource_id,
            Datasource.business_id == business.id,
        )
    )
    ds = result.scalar_one_or_none()
    if not ds:
        raise HTTPException(status_code=404, detail="Datasource not found.")
    ds.is_active = False
    await db.commit()
    return {"status": "disconnected", "id": datasource_id}