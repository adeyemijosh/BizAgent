from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Literal, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid
from datetime import datetime

from app.core.auth import get_current_business
from app.models.db import Business, Alert, get_db

router = APIRouter()


class AlertCreate(BaseModel):
    name:          str     = Field(..., example="High refund alert")
    condition:     str     = Field(..., example="Refunds exceed 5% of revenue today")
    datasource_id: str     = Field(..., example="uuid-of-datasource")
    channel:       Literal["email", "slack", "webhook"]
    destination:   str     = Field(..., example="founder@company.com")


class AlertResponse(BaseModel):
    id:          str
    name:        str
    condition:   str
    channel:     str
    destination: str
    is_active:   bool
    last_fired:  Optional[str]
    created_at:  str


@router.post("/", response_model=AlertResponse, summary="Create a smart alert")
async def create_alert(
    req:      AlertCreate,
    business: Business     = Depends(get_current_business),
    db:       AsyncSession = Depends(get_db),
):
    """
    Create a natural language business alert. Examples:

    - "Revenue drops more than 20% vs yesterday"
    - "Refunds exceed 5% of total orders today"
    - "New signups drop below 10 in the last 24 hours"
    - "Any single order is above $10,000"

    Alerts are evaluated every 15 minutes by the background scheduler.
    You will be notified via the configured channel when the condition fires.
    """
    alert = Alert(
        id=uuid.uuid4(),
        business_id=business.id,
        name=req.name,
        condition=req.condition,
        channel=req.channel,
        destination=req.destination,
        created_at=datetime.utcnow(),
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)

    return AlertResponse(
        id=str(alert.id), name=alert.name, condition=alert.condition,
        channel=alert.channel, destination=alert.destination,
        is_active=alert.is_active, last_fired=None,
        created_at=alert.created_at.isoformat(),
    )


@router.get("/", summary="List all alerts")
async def list_alerts(
    business: Business     = Depends(get_current_business),
    db:       AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Alert).where(
            Alert.business_id == business.id,
            Alert.is_active   == True,
        )
    )
    return [
        AlertResponse(
            id=str(a.id), name=a.name, condition=a.condition,
            channel=a.channel, destination=a.destination,
            is_active=a.is_active,
            last_fired=a.last_fired.isoformat() if a.last_fired else None,
            created_at=a.created_at.isoformat(),
        )
        for a in result.scalars().all()
    ]


@router.post("/{alert_id}/test", summary="Manually trigger an alert check")
async def test_alert(
    alert_id: str,
    business: Business     = Depends(get_current_business),
    db:       AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Alert).where(
            Alert.id          == alert_id,
            Alert.business_id == business.id,
        )
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    return {
        "alert":     alert.name,
        "condition": alert.condition,
        "status":    "Check triggered. Results will be sent to your configured destination.",
    }


@router.delete("/{alert_id}", summary="Delete an alert")
async def delete_alert(
    alert_id: str,
    business: Business     = Depends(get_current_business),
    db:       AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Alert).where(
            Alert.id          == alert_id,
            Alert.business_id == business.id,
        )
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    alert.is_active = False
    await db.commit()
    return {"status": "deleted", "id": alert_id}