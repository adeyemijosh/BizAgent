from sqlalchemy import (
    Column, String, DateTime, Boolean, Text, ForeignKey, JSON,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime
import uuid

from app.core.config import settings

Base = declarative_base()

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


# ── Models ────────────────────────────────────────────────────

class Business(Base):
    __tablename__ = "businesses"

    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name       = Column(String(255), nullable=False)
    email      = Column(String(255), nullable=False)
    api_key    = Column(String(64), unique=True, nullable=False, index=True)
    plan       = Column(String(50), default="starter")  # starter | pro | enterprise
    is_active  = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    datasources = relationship("Datasource", back_populates="business", cascade="all, delete-orphan")
    queries     = relationship("QueryLog",   back_populates="business", cascade="all, delete-orphan")
    alerts      = relationship("Alert",      back_populates="business", cascade="all, delete-orphan")


class Datasource(Base):
    __tablename__ = "datasources"

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_id = Column(UUID(as_uuid=True), ForeignKey("businesses.id"), nullable=False)
    name        = Column(String(255), nullable=False)
    type        = Column(String(50), nullable=False)   # postgres | mysql | shopify | stripe
    config      = Column(JSON, nullable=False)          # connection credentials
    is_active   = Column(Boolean, default=True)
    created_at  = Column(DateTime, default=datetime.utcnow)
    last_synced = Column(DateTime, nullable=True)

    business = relationship("Business", back_populates="datasources")


class QueryLog(Base):
    __tablename__ = "query_logs"

    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_id   = Column(UUID(as_uuid=True), ForeignKey("businesses.id"), nullable=False)
    datasource_id = Column(UUID(as_uuid=True), ForeignKey("datasources.id"), nullable=True)
    question      = Column(Text, nullable=False)
    generated_sql = Column(Text, nullable=True)
    answer        = Column(Text, nullable=False)
    chart_data    = Column(JSON, nullable=True)
    latency_ms    = Column(String(20))
    created_at    = Column(DateTime, default=datetime.utcnow)

    business = relationship("Business", back_populates="queries")


class Alert(Base):
    __tablename__ = "alerts"

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_id = Column(UUID(as_uuid=True), ForeignKey("businesses.id"), nullable=False)
    name        = Column(String(255), nullable=False)
    condition   = Column(Text, nullable=False)       # natural language: "refunds > 5%"
    channel     = Column(String(50), nullable=False) # email | slack | webhook
    destination = Column(String(500), nullable=False)
    is_active   = Column(Boolean, default=True)
    last_fired  = Column(DateTime, nullable=True)
    created_at  = Column(DateTime, default=datetime.utcnow)

    business = relationship("Business", back_populates="alerts")