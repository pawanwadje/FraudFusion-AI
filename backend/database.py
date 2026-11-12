import time
import logging
from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.exc import OperationalError
from backend.config import settings

logger = logging.getLogger("fraudfusion.database")

Base = declarative_base()

def get_engine(url: str, is_migration: bool = False):
    """Create SQLAlchemy engine with appropriate connection pooling settings."""
    if is_migration:
        # Direct connection for migrations does not require pooling
        return create_engine(url, echo=False)
    
    # Pooled connection for FastAPI runtime application
    return create_engine(
        url,
        pool_pre_ping=True,      # Tests connection liveliness before checkout (handles Neon auto-suspend)
        pool_recycle=300,        # Recycle connections every 5 minutes
        pool_size=5,             # Base pool connections
        max_overflow=10,         # Maximum overflow connections
        pool_timeout=30,         # Connection timeout
        echo=False
    )

def verify_connection_with_retry(engine, max_retries: int = 3, initial_delay: float = 1.0) -> bool:
    """Retry connection with short exponential backoff to handle Neon cold-starts gracefully."""
    delay = initial_delay
    last_error = None
    for attempt in range(1, max_retries + 1):
        try:
            with engine.connect() as conn:
                result = conn.execute(text("SELECT 1")).scalar()
                if result == 1:
                    logger.info("Database connection verified successfully.")
                    return True
        except OperationalError as e:
            last_error = e
            logger.warning(
                f"Database connection attempt {attempt}/{max_retries} failed. Retrying in {delay:.1f}s..."
            )
            time.sleep(delay)
            delay *= 2
        except Exception as e:
            last_error = e
            logger.error(f"Unexpected database connection error: {str(e)}")
            break
            
    logger.error(f"Failed to connect to database after {max_retries} attempts.")
    if last_error:
        raise last_error
    return False

# Application engine and session factory
engine = get_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency for yielding database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
