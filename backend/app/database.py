import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
url=os.getenv("DATABASE_URL")
if url and url.startswith("postgres://"): url=url.replace("postgres://","postgresql+psycopg://",1)
elif url and url.startswith("postgresql://") and "+psycopg" not in url: url=url.replace("postgresql://","postgresql+psycopg://",1)
_engine=create_engine(url,pool_pre_ping=True,pool_recycle=300) if url else None
SessionLocal=sessionmaker(bind=_engine,autoflush=False,autocommit=False) if _engine else None
def get_db():
    if SessionLocal is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=503,detail={"code":"DATABASE_NOT_CONFIGURED","message":"Authentication database is not configured."})
    db=SessionLocal()
    try: yield db
    finally: db.close()
