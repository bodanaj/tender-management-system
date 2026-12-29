from __future__ import annotations
import hashlib, os, re, secrets, uuid
from datetime import datetime, timedelta, timezone
from typing import Annotated
import jwt
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pwdlib import PasswordHash
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, select, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker, object_session

APP_ENV = os.getenv("APP_ENV", "production" if os.getenv("VERCEL") else "development").lower()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./statetender.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
JWT_SECRET = os.getenv("JWT_SECRET_KEY", "")
if APP_ENV == "production" and (len(JWT_SECRET) < 32 or not os.getenv("DATABASE_URL")):
    raise RuntimeError("Production requires DATABASE_URL and JWT_SECRET_KEY (32+ characters).")
JWT_SECRET = JWT_SECRET or "local-development-only-change-this-secret-32-chars"
COOKIE_SECURE = APP_ENV == "production"
COOKIE_SAMESITE = os.getenv("COOKIE_SAMESITE", "lax").lower()
if COOKIE_SAMESITE not in {"lax", "strict", "none"}:
    raise RuntimeError("COOKIE_SAMESITE must be lax, strict, or none.")
if COOKIE_SAMESITE == "none" and not COOKIE_SECURE:
    raise RuntimeError("SameSite=None cookies require HTTPS.")
HASHER = PasswordHash.recommended()
DUMMY_HASH = HASHER.hash("constant-dummy-password-for-timing-equalization")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

class Base(DeclarativeBase): pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(32), default="viewer")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class AuthSession(Base):
    __tablename__ = "auth_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    refresh_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    csrf_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class AuthAttempt(Base):
    __tablename__ = "auth_attempts"
    bucket: Mapped[str] = mapped_column(String(255), primary_key=True)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    count: Mapped[int] = mapped_column(Integer, default=0)

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()
Db = Annotated[Session, Depends(get_db)]
ROLES = {"admin", "tender_manager", "bid_officer", "viewer"}
PERMISSIONS = {
    "admin": ["dashboard:read","tenders:read","tenders:write","applications:manage","documents:manage","calendar:manage","users:manage"],
    "tender_manager": ["dashboard:read","tenders:read","tenders:write","applications:manage","documents:manage","calendar:manage"],
    "bid_officer": ["dashboard:read","tenders:read","applications:manage","documents:manage","calendar:read"],
    "viewer": ["dashboard:read","tenders:read","calendar:read"],
}
class SignupBody(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=12, max_length=128)
class LoginBody(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)
class RoleBody(BaseModel): role: str
class ActiveBody(BaseModel): is_active: bool

def digest(value: str) -> str: return hashlib.sha256(value.encode()).hexdigest()
def email_ok(value: str) -> bool: return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value))
def payload(user: User) -> dict:
    return {"id":user.id,"name":user.name,"email":user.email,"role":user.role,"permissions":PERMISSIONS[user.role],"is_active":user.is_active}
def set_cookies(response: Response, access: str, refresh: str, csrf: str):
    common = {"secure":COOKIE_SECURE,"samesite":COOKIE_SAMESITE,"path":"/"}
    response.set_cookie("st_access",access,httponly=True,max_age=900,**common)
    response.set_cookie("st_refresh",refresh,httponly=True,max_age=604800,**common)
    response.set_cookie("st_csrf",csrf,httponly=False,max_age=604800,**common)
def clear_cookies(response: Response):
    for name in ("st_access","st_refresh","st_csrf"):
        response.delete_cookie(name,path="/",secure=COOKIE_SECURE,httponly=name!="st_csrf",samesite=COOKIE_SAMESITE)
def issue_session(db: Session, user: User, response: Response) -> str:
    sid, refresh, csrf = str(uuid.uuid4()), secrets.token_urlsafe(48), secrets.token_urlsafe(32)
    db.add(AuthSession(id=sid,user_id=user.id,refresh_hash=digest(refresh),csrf_hash=digest(csrf),expires_at=datetime.now(timezone.utc)+timedelta(days=7)))
    db.commit()
    now = datetime.now(timezone.utc)
    access = jwt.encode({"sub":user.id,"sid":sid,"iat":now,"exp":now+timedelta(minutes=15)},JWT_SECRET,algorithm="HS256")
    set_cookies(response,access,refresh,csrf)
    return csrf
def rate_limit(db: Session, request: Request, action: str, limit: int):
    now = datetime.now(timezone.utc)
    key = f"{action}:{request.client.host if request.client else 'unknown'}"
    bucket = db.get(AuthAttempt,key)
    if bucket is None:
        bucket=AuthAttempt(bucket=key,window_start=now,count=0); db.add(bucket)
    else:
        start=bucket.window_start
        if start.tzinfo is None: start=start.replace(tzinfo=timezone.utc)
        if (now-start).total_seconds() >= 60: bucket.window_start=now; bucket.count=0
    if bucket.count >= limit: raise HTTPException(429,"Too many attempts. Try again in one minute.")
    bucket.count += 1; db.commit()
def current_context(request: Request, db: Db):
    token=request.cookies.get("st_access")
    if not token: raise HTTPException(401,"Authentication required.")
    try:
        claims=jwt.decode(token,JWT_SECRET,algorithms=["HS256"])
        user=db.get(User,claims["sub"]); session=db.get(AuthSession,claims["sid"])
    except (jwt.PyJWTError,KeyError,TypeError):
        raise HTTPException(401,"Invalid or expired session.")
    expiry=session.expires_at if session else None
    if expiry and expiry.tzinfo is None: expiry=expiry.replace(tzinfo=timezone.utc)
    if not user or not user.is_active or not session or session.revoked_at or expiry <= datetime.now(timezone.utc):
        raise HTTPException(401,"Session is no longer active.")
    return user,session
def require_csrf(request: Request, context=Depends(current_context)):
    _, session=context
    cookie=request.cookies.get("st_csrf",""); header=request.headers.get("x-csrf-token","")
    if not cookie or not header or not secrets.compare_digest(cookie,header) or not secrets.compare_digest(digest(header),session.csrf_hash):
        raise HTTPException(403,"CSRF validation failed.")
    return context
def require_permission(permission: str):
    def check(context=Depends(current_context)):
        user,_=context
        if permission not in PERMISSIONS.get(user.role,[]): raise HTTPException(403,"You do not have permission to perform this action.")
        return user
    return check

router=APIRouter(prefix="/api/auth",tags=["authentication"])
@router.post("/signup",status_code=201)
def signup(body: SignupBody,request: Request,response: Response,db: Db):
    rate_limit(db,request,"signup",5)
    email=body.email.strip().lower()
    if not email_ok(email): raise HTTPException(422,"Enter a valid email address.")
    if len(body.password)<12: raise HTTPException(422,"Password must be at least 12 characters.")
    if db.scalar(select(User).where(User.email==email)): raise HTTPException(409,"An account with this email already exists.")
    user=User(name=body.name.strip(),email=email,password_hash=HASHER.hash(body.password),role="viewer")
    db.add(user); db.commit(); db.refresh(user)
    csrf=issue_session(db,user,response)
    return {"user":payload(user),"csrf_token":csrf}
@router.post("/login")
def login(body: LoginBody,request: Request,response: Response,db: Db):
    rate_limit(db,request,"login",10)
    user=db.scalar(select(User).where(User.email==body.email.strip().lower()))
    valid=HASHER.verify(body.password,user.password_hash if user else DUMMY_HASH)
    if not user or not valid: raise HTTPException(401,"Email or password is incorrect.")
    if not user.is_active: raise HTTPException(403,"This account has been disabled.")
    csrf=issue_session(db,user,response)
    return {"user":payload(user),"csrf_token":csrf}
@router.get("/me")
def me(context=Depends(current_context)): return {"user":payload(context[0])}
@router.get("/csrf")
def csrf_token(response: Response,context=Depends(current_context)):
    _,session=context; token=secrets.token_urlsafe(32); session.csrf_hash=digest(token)
    db=object_session(session); db.commit()
    response.set_cookie("st_csrf",token,httponly=False,secure=COOKIE_SECURE,samesite=COOKIE_SAMESITE,path="/",max_age=604800)
    return {"csrf_token":token}
@router.post("/refresh")
def refresh(request: Request,response: Response,db: Db):
    rate_limit(db,request,"refresh",30)
    raw=request.cookies.get("st_refresh",""); csrf=request.cookies.get("st_csrf",""); header=request.headers.get("x-csrf-token","")
    if not raw or not csrf or not header or not secrets.compare_digest(csrf,header): raise HTTPException(403,"CSRF validation failed.")
    session=db.scalar(select(AuthSession).where(AuthSession.refresh_hash==digest(raw)))
    expiry=session.expires_at if session else None
    if expiry and expiry.tzinfo is None: expiry=expiry.replace(tzinfo=timezone.utc)
    if not session or session.revoked_at or expiry<=datetime.now(timezone.utc): clear_cookies(response); raise HTTPException(401,"Refresh session expired.")
    if not secrets.compare_digest(digest(csrf),session.csrf_hash): raise HTTPException(403,"CSRF validation failed.")
    user=db.get(User,session.user_id)
    if not user or not user.is_active: session.revoked_at=datetime.now(timezone.utc); db.commit(); clear_cookies(response); raise HTTPException(401,"Account is not active.")
    session.revoked_at=datetime.now(timezone.utc); db.commit()
    new_csrf=issue_session(db,user,response)
    return {"user":payload(user),"csrf_token":new_csrf}
@router.post("/logout")
def logout(response: Response,context=Depends(require_csrf)):
    _,session=context; session.revoked_at=datetime.now(timezone.utc); object_session(session).commit(); clear_cookies(response); return {"ok":True}
@router.get("/users")
def users(db: Db,_admin: User=Depends(require_permission("users:manage"))):
    return {"users":[payload(u) for u in db.scalars(select(User).order_by(User.created_at.desc())).all()]}
@router.patch("/users/{user_id}/role")
def change_role(user_id: str,body: RoleBody,db: Db,_csrf=Depends(require_csrf),_admin: User=Depends(require_permission("users:manage"))):
    if body.role not in ROLES: raise HTTPException(422,"Unknown role.")
    user=db.get(User,user_id)
    if not user: raise HTTPException(404,"User not found.")
    user.role=body.role; db.commit(); return {"user":payload(user)}
@router.patch("/users/{user_id}/active")
def change_active(user_id: str,body: ActiveBody,db: Db,_csrf=Depends(require_csrf),admin: User=Depends(require_permission("users:manage"))):
    user=db.get(User,user_id)
    if not user: raise HTTPException(404,"User not found.")
    if user.id==admin.id and not body.is_active: raise HTTPException(400,"You cannot disable your own account.")
    user.is_active=body.is_active
    if not body.is_active:
        for s in db.scalars(select(AuthSession).where(AuthSession.user_id==user.id,AuthSession.revoked_at.is_(None))).all(): s.revoked_at=datetime.now(timezone.utc)
    db.commit(); return {"user":payload(user)}

app=FastAPI(title="StateTender API",version="0.2.0",description="Tender workspace API with authentication and RBAC.")
origins=[v.strip() for v in os.getenv("CORS_ORIGINS","http://localhost:5173,http://127.0.0.1:5173").split(",") if v.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=True,allow_methods=["GET","POST","PATCH","DELETE"],allow_headers=["Content-Type","X-CSRF-Token"])
app.include_router(router)
@app.on_event("startup")
def initialize_database():
    Base.metadata.create_all(bind=engine)
    email=os.getenv("BOOTSTRAP_ADMIN_EMAIL","").strip().lower()
    password=os.getenv("BOOTSTRAP_ADMIN_PASSWORD","")
    if email and password:
        db=SessionLocal()
        try:
            if not db.scalar(select(User).where(User.email==email)):
                db.add(User(name="Workspace Administrator",email=email,password_hash=HASHER.hash(password),role="admin"))
                db.commit()
        finally:
            db.close()
@app.get("/api/health")
def health(): return {"status":"ok","service":"statetender-api","version":"0.2.0"}
@app.get("/api/tenders")
def list_tenders(_user: User=Depends(require_permission("tenders:read"))):
    # Empty until verified official tender-source adapters are connected.
    return []
