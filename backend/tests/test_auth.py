import os
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_auth.db")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key-that-is-long-enough-123456")
os.environ.setdefault("APP_ENV", "test")

import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parents[1]))\n\nfrom fastapi.testclient import TestClient
from sqlalchemy import select
from app.main import app, Base, engine, SessionLocal, User, AuthSession

def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

def test_signup_login_me_logout_and_csrf():
    with TestClient(app) as client:
        response = client.post("/api/auth/signup", json={"name":"Test User","email":"TEST@example.com","password":"StrongPassword123!"})
        assert response.status_code == 201
        data = response.json()
        assert data["user"]["role"] == "viewer"
        assert "users:manage" not in data["user"]["permissions"]
        assert client.cookies.get("st_access")
        assert client.cookies.get("st_refresh")
        csrf = data["csrf_token"]
        assert client.get("/api/auth/me").status_code == 200
        assert client.post("/api/auth/logout").status_code == 403
        assert client.post("/api/auth/logout", headers={"X-CSRF-Token":csrf}).status_code == 200
        assert client.get("/api/auth/me").status_code == 401
        login = client.post("/api/auth/login", json={"email":"test@example.com","password":"StrongPassword123!"})
        assert login.status_code == 200
        assert client.get("/api/auth/me").json()["user"]["email"] == "test@example.com"

def test_password_policy_duplicate_and_no_role_escalation():
    with TestClient(app) as client:
        weak = client.post("/api/auth/signup", json={"name":"Weak User","email":"weak@example.com","password":"short"})
        assert weak.status_code == 422
        created = client.post("/api/auth/signup", json={"name":"Normal User","email":"normal@example.com","password":"LongEnoughPassword123!" ,"role":"admin"})
        assert created.status_code == 201
        assert created.json()["user"]["role"] == "viewer"
        duplicate = client.post("/api/auth/signup", json={"name":"Normal User","email":"NORMAL@example.com","password":"LongEnoughPassword123!"})
        assert duplicate.status_code == 409

def test_rbac_and_admin_role_management():
    with TestClient(app) as client:
        viewer = client.post("/api/auth/signup", json={"name":"Viewer User","email":"viewer@example.com","password":"LongEnoughPassword123!"})
        assert viewer.status_code == 201
        csrf = viewer.json()["csrf_token"]
        assert client.get("/api/auth/users").status_code == 403
        assert client.get("/api/tenders").status_code == 200
        db = SessionLocal()
        try:
            admin = User(name="Admin User",email="admin@example.com",password_hash=__import__("app.main",fromlist=["HASHER"]).HASHER.hash("AdminPassword123!"),role="admin")
            db.add(admin); db.commit(); db.refresh(admin)
            viewer_id = db.scalar(select(User).where(User.email=="viewer@example.com")).id
            admin_id = admin.id
        finally:
            db.close()
        client.post("/api/auth/logout",headers={"X-CSRF-Token":csrf})
        login = client.post("/api/auth/login",json={"email":"admin@example.com","password":"AdminPassword123!"})
        assert login.status_code == 200
        admin_csrf = login.json()["csrf_token"]
        listed = client.get("/api/auth/users")
        assert listed.status_code == 200
        changed = client.patch(f"/api/auth/users/{viewer_id}/role",json={"role":"bid_officer"},headers={"X-CSRF-Token":admin_csrf})
        assert changed.status_code == 200
        assert changed.json()["user"]["role"] == "bid_officer"
        disabled = client.patch(f"/api/auth/users/{viewer_id}/active",json={"is_active":False},headers={"X-CSRF-Token":admin_csrf})
        assert disabled.status_code == 200
        client.post("/api/auth/logout",headers={"X-CSRF-Token":admin_csrf})
        user_login = client.post("/api/auth/login",json={"email":"viewer@example.com","password":"LongEnoughPassword123!"})
        assert user_login.status_code == 403

def test_refresh_rotates_session_token():
    with TestClient(app) as client:
        signup = client.post("/api/auth/signup",json={"name":"Refresh User","email":"refresh@example.com","password":"LongEnoughPassword123!"})
        old_refresh = client.cookies.get("st_refresh")
        csrf = signup.json()["csrf_token"]
        refreshed = client.post("/api/auth/refresh",headers={"X-CSRF-Token":csrf})
        assert refreshed.status_code == 200
        new_refresh = client.cookies.get("st_refresh")
        assert new_refresh and new_refresh != old_refresh
        replay = client.post("/api/auth/refresh",headers={"X-CSRF-Token":refreshed.json()["csrf_token"]},cookies={"st_refresh":old_refresh,"st_csrf":refreshed.json()["csrf_token"]})
        assert replay.status_code == 401
