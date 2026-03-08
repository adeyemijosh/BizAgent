from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import os

from app.core.auth import get_current_business
from app.models.db import Business, Datasource, get_db
from app.services.agent import run_agent
from app.services.connector import get_schema

router = APIRouter()

WIDGET_JS_PATH = os.path.join(os.path.dirname(__file__), "../../../../widget/bizagent.js")


class WidgetQueryRequest(BaseModel):
    question:      str            = Field(..., min_length=3)
    api_key:       str            = Field(..., description="Your BizAgent API key")
    datasource_id: Optional[str] = None
    history:       Optional[list] = []


@router.post("/query", summary="Widget query endpoint (internal — used by the JS widget)")
async def widget_query(
    req: WidgetQueryRequest,
    db:  AsyncSession = Depends(get_db),
):
    """
    Used internally by the embeddable JS widget.
    Accepts the API key in the request body (not header) for browser compatibility.
    """
    result = await db.execute(
        select(Business).where(
            Business.api_key  == req.api_key,
            Business.is_active == True,
        )
    )
    business = result.scalar_one_or_none()
    if not business:
        raise HTTPException(status_code=401, detail="Invalid API key.")

    schema     = "No database connected."
    datasource = None

    if req.datasource_id:
        ds_result = await db.execute(
            select(Datasource).where(
                Datasource.id          == req.datasource_id,
                Datasource.business_id == business.id,
                Datasource.is_active   == True,
            )
        )
        datasource = ds_result.scalar_one_or_none()
        if datasource:
            try:
                schema = await get_schema(datasource)
            except Exception:
                schema = "Could not load schema."

    agent_result = await run_agent(
        question=req.question,
        schema=schema,
        context=f"Business: {business.name}",
        history=req.history or [],
    )

    return {
        "answer":    agent_result.get("answer", ""),
        "insight":   agent_result.get("insight", ""),
        "chart":     agent_result.get("chart"),
        "follow_up": agent_result.get("follow_up"),
    }


@router.get("/snippet", summary="Get the HTML embed snippet for your website")
async def get_snippet(
    business: Business     = Depends(get_current_business),
    db:       AsyncSession = Depends(get_db),
):
    """Returns the one-line HTML snippet to paste into your website."""
    result = await db.execute(
        select(Datasource).where(
            Datasource.business_id == business.id,
            Datasource.is_active   == True,
        ).limit(1)
    )
    ds    = result.scalar_one_or_none()
    ds_id = str(ds.id) if ds else ""

    snippet = f"""<!-- BizAgent Widget -->
<script>
  window.BizAgentConfig = {{
    apiKey: "{business.api_key}",
    datasourceId: "{ds_id}",
    businessName: "{business.name}",
    theme: "dark",
    position: "bottom-right"
  }};
</script>
<script src="https://yourdomain.com/bizagent.js" async></script>
<!-- End BizAgent Widget -->"""

    return {
        "snippet":      snippet,
        "instructions": "Paste this snippet before </body> on any page of your website.",
    }