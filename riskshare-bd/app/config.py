from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://riskshare:password@localhost:5432/riskshare_bd"
    SECRET_KEY: str = "change-this-in-production-must-be-32-chars-min"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    APP_NAME: str = "RiskShare BD"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Business rules
    PLATFORM_FEE_PER_THOUSAND: float = 1.0    # ১ টাকা প্রতি ১০০০ টাকায়
    SECURITY_DEPOSIT_PERCENT: float = 1.0      # ১% জামানত
    APPROVAL_DAYS: int = 3                     # ৩ কার্যদিবসে অনুমোদন

    class Config:
        env_file = ".env"


settings = Settings()
