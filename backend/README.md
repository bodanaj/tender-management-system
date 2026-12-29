# StateTender API
FastAPI service for Vercel Functions + Neon PostgreSQL.

Required environment: DATABASE_URL, AUTH_SECRET (32+ random characters), APP_ENV=production, CORS_ORIGINS (exact frontend origins).

- POST /api/auth/register — public registration; role is always USER.
- POST /api/auth/login — email/password.
- GET /api/auth/me — current session.
- POST /api/auth/logout — clears HttpOnly cookie.
- GET /api/admin/users — ADMIN or SUPER_ADMIN.
- PATCH /api/admin/users/{id}/role — SUPER_ADMIN only.

Elevated roles must be assigned by a verified super-admin. Public registration can never choose an elevated role. Provision the first super-admin through a controlled operator database procedure after Neon is connected. Never put secrets in frontend variables.
