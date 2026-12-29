import os
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address
from .database import get_db
from .models import AuditLog, Role, User
from .security import create_access_token, decode_access_token, hash_password, verify_password
limiter=Limiter(key_func=get_remote_address)
router=APIRouter(prefix="/api/auth",tags=["authentication"])
admin_router=APIRouter(prefix="/api/admin",tags=["administration"])
COOKIE="st_session"
class RegisterBody(BaseModel):
    name:str=Field(min_length=2,max_length=120)
    email:EmailStr
    password:str=Field(min_length=12,max_length=128)
class LoginBody(BaseModel):
    email:EmailStr
    password:str=Field(min_length=1,max_length=128)
class RoleUpdate(BaseModel): role:Role
def payload(u): return {"id":u.id,"name":u.name,"email":u.email,"role":u.role.value,"is_active":u.is_active}
def set_session(response,u):
    prod=os.getenv("APP_ENV","production")=="production"
    response.set_cookie(COOKIE,create_access_token(u.id,u.role.value),httponly=True,secure=prod,samesite="none" if prod else "lax",max_age=43200,path="/")
def current_user(request:Request,db:Session=Depends(get_db)):
    token=request.cookies.get(COOKIE)
    if not token: raise HTTPException(401,detail={"code":"AUTH_REQUIRED","message":"Please sign in."})
    try: uid=int(decode_access_token(token)["sub"])
    except Exception: raise HTTPException(401,detail={"code":"INVALID_SESSION","message":"Your session is invalid or expired."})
    u=db.get(User,uid)
    if not u or not u.is_active: raise HTTPException(401,detail={"code":"ACCOUNT_UNAVAILABLE","message":"This account is unavailable."})
    return u
def require_roles(*roles):
    def check(u:User=Depends(current_user)):
        if u.role not in roles: raise HTTPException(403,detail={"code":"PERMISSION_DENIED","message":"You do not have permission to perform this action."})
        return u
    return check
@router.post("/register",status_code=201)
@limiter.limit("5/hour")
def register(request:Request,body:RegisterBody,response:Response,db:Session=Depends(get_db)):
    email=body.email.lower().strip()
    if db.scalar(select(User.id).where(User.email==email)): raise HTTPException(409,detail={"code":"EMAIL_EXISTS","message":"An account with this email already exists."})
    u=User(name=body.name.strip(),email=email,password_hash=hash_password(body.password),role=Role.USER)
    db.add(u); db.flush(); db.add(AuditLog(user_id=u.id,action="REGISTER")); db.commit(); db.refresh(u); set_session(response,u)
    return {"user":payload(u)}
@router.post("/login")
@limiter.limit("10/15minutes")
def login(request:Request,body:LoginBody,response:Response,db:Session=Depends(get_db)):
    u=db.scalar(select(User).where(User.email==body.email.lower().strip()))
    if not u or not verify_password(body.password,u.password_hash) or not u.is_active: raise HTTPException(401,detail={"code":"INVALID_CREDENTIALS","message":"Email or password is incorrect."})
    db.add(AuditLog(user_id=u.id,action="LOGIN")); db.commit(); set_session(response,u)
    return {"user":payload(u)}
@router.get("/me")
def me(u:User=Depends(current_user)): return {"user":payload(u)}
@router.post("/logout")
def logout(response:Response):
    prod=os.getenv("APP_ENV","production")=="production"
    response.delete_cookie(COOKIE,path="/",httponly=True,secure=prod,samesite="none" if prod else "lax")
    return {"ok":True}
@admin_router.get("/users")
def list_users(db:Session=Depends(get_db),_:User=Depends(require_roles(Role.SUPER_ADMIN,Role.ADMIN))):
    return {"users":[payload(u) for u in db.scalars(select(User).order_by(User.created_at.desc()).limit(500)).all()]}
@admin_router.patch("/users/{user_id}/role")
def change_role(user_id:int,body:RoleUpdate,db:Session=Depends(get_db),actor:User=Depends(require_roles(Role.SUPER_ADMIN))):
    target=db.get(User,user_id)
    if not target: raise HTTPException(404,detail={"code":"USER_NOT_FOUND","message":"User not found."})
    if target.id==actor.id and body.role!=Role.SUPER_ADMIN: raise HTTPException(400,detail={"code":"CANNOT_DEMOTE_SELF","message":"You cannot remove your own super-admin role."})
    target.role=body.role; db.add(AuditLog(user_id=actor.id,action=f"ROLE_CHANGE:{target.id}:{body.role.value}")); db.commit(); db.refresh(target)
    return {"user":payload(target)}
