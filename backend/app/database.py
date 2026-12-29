import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Vercel's Neon integration prefixes generated variables with the project/store
# name (TENDER_). Keep DATABASE_URL as the explicit override for local/custom
# deployments, then fall back to the generated Neon connection variables.
url = (
    os.getenv("DATABASE_URL")
    or os.getenv("TENDER_DATABASE_URL")
    or os.getenv("POSTGRES_URL")
    or os.getenv("TENDER_POSTGRES_URL")
)

if url and url.startswith("postgres://"):
    url = url.replace("postgres://", "postgresql+psycopg://", 1)
elif url and url.startswith("postgresql://") and "+psycopg" not in url:
    url = url.replace("postgresql://", "postgresql+psycopg://", 1)

_engine = create_engine(url, pool_pre_ping=True, pool_recycle=300) if url else None
SessionLocal = (
    sessionmaker(bind=_engine, autoflush=False, autocommit=False)
    if _engine
    else None
)


def get_db():
    if SessionLocal is None:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=503,
            detail={
                "code": "DATABASE_NOT_CONFIGURED",
                "message": "Authentication database is not configured.",
            },
        )
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
