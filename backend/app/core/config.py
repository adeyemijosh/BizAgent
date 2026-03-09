from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "BizAgent"
    DEBUG: bool = False
    SECRET_KEY: str = "change-this-in-production"

    # Anthropic
    ANTHROPIC_API_KEY: str = ""

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://bizagent:bizagent@db:5432/bizagent"

    # Redis
    REDIS_URL: str = "redis://redis:6379"

    # Email
    SENDGRID_API_KEY: Optional[str] = None
    FROM_EMAIL: str = "alerts@yourdomain.com"

    # Slack
    SLACK_BOT_TOKEN: Optional[str] = None

    # Widget
    WIDGET_ALLOWED_ORIGINS: str = "*"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
