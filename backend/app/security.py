import os
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
password_hash = PasswordHash.recommended()
def hash_password(password: str) -> str:
    return password_hash.hash(password)
def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)
def create_access_token(user_id: int, role: str) -> str:
    secret = os.getenv("AUTH_SECRET")
    if not secret or len(secret) < 32: raise RuntimeError("AUTH_SECRET must contain at least 32 characters")
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub":str(user_id),"role":role,"iat":now,"exp":now+timedelta(hours=12)},secret,algorithm="HS256")
def decode_access_token(token: str) -> dict:
    secret = os.getenv("AUTH_SECRET")
    if not secret or len(secret) < 32: raise RuntimeError("AUTH_SECRET is not configured")
    return jwt.decode(token,secret,algorithms=["HS256"],options={"require":["sub","exp","iat"]})
