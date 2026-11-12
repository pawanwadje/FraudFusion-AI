import os
import re
from typing import Optional
from dotenv import load_dotenv

# Load .env file
load_dotenv(".env")

def normalize_db_url(url: Optional[str]) -> str:
    """Ensure database URL uses postgresql+psycopg:// and valid query parameters."""
    if not url:
        return ""
    # Replace standard postgresql:// prefix with postgresql+psycopg://
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    elif url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    return url

def get_direct_db_url(pooled_url: Optional[str], direct_url: Optional[str] = None) -> str:
    """Return direct non-pooled connection URL for Alembic migrations."""
    if direct_url:
        return normalize_db_url(direct_url)
    if not pooled_url:
        return ""
    normalized = normalize_db_url(pooled_url)
    # If host has -pooler in Neon, remove it for direct connection
    # e.g., ep-xxx-pooler.region.neon.tech -> ep-xxx.region.neon.tech
    return re.sub(r'(-pooler)(\.[a-zA-Z0-9-]+\.[a-zA-Z0-9-]+\.neon\.tech)', r'\2', normalized)

class Settings:
    APP_ENV: str = os.getenv("APP_ENV", "development")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama3-70b-8192")
    
    # Raw DB strings
    _RAW_DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    _RAW_DATABASE_URL_DIRECT: str = os.getenv("DATABASE_URL_DIRECT", "")
    
    @property
    def DATABASE_URL(self) -> str:
        return normalize_db_url(self._RAW_DATABASE_URL)
        
    @property
    def DATABASE_URL_DIRECT(self) -> str:
        return get_direct_db_url(self._RAW_DATABASE_URL, self._RAW_DATABASE_URL_DIRECT)

settings = Settings()

