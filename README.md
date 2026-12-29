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