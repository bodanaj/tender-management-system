import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from .database import _engine
from .models import Base
from .auth import router as auth_router, admin_router

limiter = Limiter(key_func=get_remote_address)

@asynccontextmanager
async def lifespan(app: FastAPI):
    if _engine is not None:
        Base.metadata.create_all(bind=_engine)
    yield

app = FastAPI(title="StateTender API", version="0.2.0", description="Secure tender workspace API.", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True,
    allow_methods=["GET","POST","PUT","PATCH","DELETE"], allow_headers=["Content-Type","Authorization"])

@app.exception_handler(Exception)
async def json_exception_handler(request: Request, exc: Exception):
    # Never leak stack traces or HTML error pages to the browser.
    return JSONResponse(status_code=500, content={"error":{"code":"INTERNAL_SERVER_ERROR","message":"A server error occurred. Please try again."}})

@app.get("/api/health")
async def health():
    return {"status":"ok","service":"statetender-api","version":"0.2.0","database":"configured" if _engine else "not_configured"}

@app.get("/api/tenders")
async def list_tenders():
    return []

app.include_router(auth_router)
app.include_router(admin_router)
