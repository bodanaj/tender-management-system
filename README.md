# StateTender — Tender Management System

A responsive government tender discovery and management workspace.

## Project structure

- `frontend/` — React, TypeScript and Vite dashboard.
- `backend/` — FastAPI service foundation.

## Frontend

```bash
cd frontend
npm install
npm run dev
npm run build
```

## Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Health endpoint: `GET /api/health`

Tender endpoint: `GET /api/tenders`

## Important data and portal policy

The initial dashboard displays clearly labelled illustrative sample records only. No live government tender feed, procurement data, account, or submission workflow is connected in this scaffold. Official portal integrations must use permitted public interfaces or documented access methods. CAPTCHA and other human verification steps must remain under the user's control; this project does not bypass them.

## Deployment

The React frontend can be deployed from the `frontend` root directory on Vercel. The FastAPI backend requires a separately configured API deployment and production CORS/database settings before live integration.

## Authentication, sessions and roles

The workspace includes email/password sign-up and sign-in backed by the FastAPI service.

- Passwords are hashed with Argon2id via pwdlib; minimum password length is 12 characters.
- Access tokens are short-lived (15 minutes) and stored in HttpOnly cookies.
- Refresh tokens are random, stored only as hashes, rotated on refresh, and revoked on logout or account disable.
- State-changing authenticated requests require a double-submit CSRF token.
- Sign-up always creates a `viewer`; clients cannot self-assign elevated roles.
- Role changes and account disable/enable are restricted to administrators and checked by the API.
- Login, signup and refresh endpoints have database-backed per-IP attempt windows.
- Roles: `admin`, `tender_manager`, `bid_officer`, `viewer`.

### Local development

Start the API in one terminal:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export JWT_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export DATABASE_URL="sqlite:///./statetender.db"
uvicorn app.main:app --reload --port 8000
```

Start the frontend in another terminal:

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` requests to the FastAPI service on port 8000.

### Initial administrator

Set `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD` as server environment variables before the first API startup. The API creates that administrator once if the email does not already exist. Do not put these values in source control or a frontend environment variable. Public registration cannot create an administrator.

### Production requirements

Production startup deliberately fails unless both `DATABASE_URL` and a strong `JWT_SECRET_KEY` (at least 32 characters) are configured. Use a persistent PostgreSQL database; do not use SQLite on serverless hosting. Also set `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD`, and `CORS_ORIGINS` appropriately. Keep the frontend and API on the same origin so the HttpOnly session cookies and CSRF cookie work reliably.

Vercel Services configuration routes `/api/*` to FastAPI and all other paths to the Vite frontend. Each Vercel environment must have its own persistent database and secrets. Email verification, password-reset email delivery, MFA, and external identity providers are not included in this release.

### Tests

```bash
cd backend
pytest -q
```

GitHub Actions runs the backend authentication/RBAC tests and the frontend TypeScript/Vite production build on pushes to `feature/auth-rbac`.
