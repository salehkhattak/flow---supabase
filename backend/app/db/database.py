from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings
import os

# Fix DATABASE_URL for SQLAlchemy 2.0+ (postgres:// -> postgresql://)
database_url = settings.DATABASE_URL
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

# Create database engine
# Disable echo in TEST_MODE to reduce noise
echo_sql = settings.DEBUG and os.getenv("TEST_MODE") != "true"

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    echo=echo_sql,
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


def get_db():
    """Dependency to get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()