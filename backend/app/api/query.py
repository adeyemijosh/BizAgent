from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid
from datetime import datetime

from app.core.auth import get_current_business
from app.core.rate_limiter import RateLimiter
from app.models.db import Business, Datasource, QueryLog, get_db
from app.services.agent import run_agent
from app.services.connector import execute_query, get_schema

router = APIRouter()


# ── Schemas ───────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question:      str  = Field(..., min_length=3, max_length=500,
                                example="What was my revenue last week?")
    datasource_id: Optional[str]  = Field(None, example="uuid-of-your-datasource")
    history:       Optional[list] = Field(default=[], description="Previous messages for multi-turn context")


class QueryResponse(BaseModel):
    question:   str
    answer:     str
    insight:    str
    sql:        Optional[str]
    chart:      Optional[dict]
    follow_up:  Optional[str]
    latency_ms: str
    query_id:   str


# ── Endpoint ──────────────────────────────────────────────────

@router.post("/", response_model=QueryResponse, summary="Ask your data a question")
async def query_data(
    req:      QueryRequest,
    business: Business      = Depends(get_current_business),
    db:       AsyncSession  = Depends(get_db),
):
    """
    Ask a plain English question about your business data.

    **Example questions:**
    - "What was my revenue last week compared to the week before?"
    - "Which products have the highest return rate?"
    - "How many new customers did I get this month?"
    - "Are there any unusual patterns in my orders?"

    Connect a datasource first at `POST /api/v1/datasources/`.
    For multi-turn conversations, pass previous messages in `history`.
    """
    # Rate limit check - temporarily disabled for testing
    # await RateLimiter.check(str(business.api_key), business.plan)

    # Resolve datasource
    datasource = None
    schema     = "No database connected. Answer from general business knowledge."

    if req.datasource_id:
        result = await db.execute(
            select(Datasource).where(
                Datasource.id          == req.datasource_id,
                Datasource.business_id == business.id,
                Datasource.is_active   == True,
            )
        )
        datasource = result.scalar_one_or_none()
        if not datasource:
            raise HTTPException(status_code=404, detail="Datasource not found.")
        try:
            schema = await get_schema(datasource)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Could not reach datasource: {e}")

    # Phase 1 — generate SQL
    agent_result = await run_agent(
        question=req.question,
        schema=schema,
        context=f"Business name: {business.name}, Plan: {business.plan}",
        history=req.history or [],
    )

    # Phase 2 — execute SQL and interpret results
    if agent_result.get("sql") and datasource:
        try:
            db_results   = await execute_query(datasource, agent_result["sql"])
            agent_result = await run_agent(
                question=req.question,
                schema=schema,
                context=f"Business name: {business.name}",
                history=req.history or [],
                db_results=db_results,
            )
        except ValueError as e:
            agent_result["answer"] = f"Query blocked: {e}"
        except Exception as e:
            agent_result["answer"] = (
                f"I generated a query but hit an error fetching data: {e}. "
                "Check your datasource connection."
            )

    # Persist log
    log = QueryLog(
        id=uuid.uuid4(),
        business_id=business.id,
        datasource_id=datasource.id if datasource else None,
        question=req.question,
        generated_sql=agent_result.get("sql"),
        answer=agent_result.get("answer", ""),
        chart_data=agent_result.get("chart"),
        latency_ms=agent_result.get("latency_ms", "0"),
        created_at=datetime.utcnow(),
    )
    db.add(log)
    await db.commit()

    return QueryResponse(
        question=req.question,
        answer=agent_result.get("answer", ""),
        insight=agent_result.get("insight", ""),
        sql=agent_result.get("sql"),
        chart=agent_result.get("chart"),
        follow_up=agent_result.get("follow_up"),
        latency_ms=agent_result.get("latency_ms", "0"),
        query_id=str(log.id),
    )


@router.get("/history", summary="Get recent query history")
async def get_history(
    limit:    int          = 20,
    business: Business     = Depends(get_current_business),
    db:       AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(QueryLog)
        .where(QueryLog.business_id == business.id)
        .order_by(QueryLog.created_at.desc())
        .limit(min(limit, 100))
    )
    logs = result.scalars().all()
    return [
        {
            "id":         str(log.id),
            "question":   log.question,
            "answer":     log.answer,
            "latency_ms": log.latency_ms,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]