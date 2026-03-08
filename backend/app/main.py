import uuid
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import auth, query, datasources, alerts, widget
from app.core.config import settings

# ── App ───────────────────────────────────────────────────────

app = FastAPI(
    title="BizAgent API",
    description=(
        "AI-powered Business Intelligence Agent.\n\n"
        "Ask plain English questions about your business data and get instant answers.\n\n"
        "**Quick start:** `POST /api/v1/auth/register` → get your API key → connect a datasource → start asking."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Middleware ────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Lock down to specific origins in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_request_metadata(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start      = time.time()
    response   = await call_next(request)
    elapsed    = round((time.time() - start) * 1000, 2)
    response.headers["X-Request-ID"]   = request_id
    response.headers["X-Process-Time"] = f"{elapsed}ms"
    return response


# ── Routers ───────────────────────────────────────────────────

app.include_router(auth.router,        prefix="/api/v1/auth",        tags=["Auth"])
app.include_router(query.router,       prefix="/api/v1/query",       tags=["Query"])
app.include_router(datasources.router, prefix="/api/v1/datasources", tags=["Datasources"])
app.include_router(alerts.router,      prefix="/api/v1/alerts",      tags=["Alerts"])
app.include_router(widget.router,      prefix="/api/v1/widget",      tags=["Widget"])


# ── Health ────────────────────────────────────────────────────

@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "version": "1.0.0"}


# ── Error handlers ────────────────────────────────────────────

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail, "status": exc.status_code},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error.", "status": 500},
    )