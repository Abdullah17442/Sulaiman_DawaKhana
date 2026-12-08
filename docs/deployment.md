# Deployment Guide

Target-agnostic container + Neon PostgreSQL deployment plan for GeneralDoctor AI (Sulaiman DawaKhana), aligned with [`laws.md`](../laws.md) (ENG-5.2) and [`docs/API_CONTRACT.md`](API_CONTRACT.md).

> [!NOTE]
> **Current status:** The Emergency Safety Engine (`safety/`), PostgreSQL schemas (`database/schema/`), Atlas config (`atlas.hcl`), and `Dockerfile` are ready. A deployment stage will be wired into CI once a hosting target (e.g. Cloud Run, Fly.io, Render, AWS ECS, or VPS) is selected and the HTTP server entrypoint (`platform/`) is implemented.

---

## 1. Architecture at Runtime

- **Compute:** Single stateless container built from [`Dockerfile`](../Dockerfile) (`target: runtime`, `python:3.12-slim`, non-root `appuser`).
- **Database:** Managed **Neon PostgreSQL** (one database, module-prefixed tables).
  - **Runtime app** uses the **pooled** Neon URL (`APP_DATABASE_URL`).
  - **Migrations (Atlas)** use the **direct** (non-pooled) Neon URL (`DATABASE_URL`).
- **Storage (future `reports/` & `imaging/`):** Object storage or private volume outside the web root with generated filenames.

---

## 2. CI/CD Pipeline (ENG-5.2)

Every release must pass these stages in order — **no manual deploys from local machines, and no skipped stages**:

1. **Test Suite & Boundaries:** `cd backend && python -m pytest -q` (includes `tests/architecture/` and `tests/emergency/test_independence.py`).
2. **Emergency Gold Set:** `cd backend/src && python -m generaldoctor.safety.emergency.validation ../tests/emergency/gold/gss_v0.jsonl` (any missed emergency fails the build).
3. **Database Schema & Migration Check:** `atlas migrate validate` / `atlas migrate lint --env neon_prod` (blocks destructive changes unless explicitly approved).
4. **Database Migration (Direct URL):** `atlas migrate apply --env neon_prod` against the target Neon branch before rolling out new app containers.
5. **Container Build & Push:** `docker build --target runtime -t generaldoctor-backend:<tag> .`
6. **Deploy:** Roll out the new image to the chosen hosting target and verify `GET /api/v1/health`.

---

## 3. Environment Variables & Secrets

Store all secrets in the hosting platform's secret manager (never commit `.env` or keys):

| Variable | Purpose | Notes |
|---|---|---|
| `APP_DATABASE_URL` | Backend Postgres connection | Use Neon **pooled** (`-pooler`) URL with `sslmode=require` |
| `DATABASE_URL` | Atlas migrations (CI/CD only) | Use Neon **direct** (non-pooler) URL |
| `GEMINI_API_KEY` | Optional ER-15 / explanation LLM | Leave unset if external model processing is disabled |
| `GENERALDOCTOR_GEMINI_MODEL` | Gemini model name | Default: `gemini-2.5-flash` |
| `AUTH_SIGNING_KEY` | Session token signing | Required once `platform/` auth is enabled |

---

## 4. Production Readiness Checklist

- [ ] **Hosting target chosen** and CI deploy job added to `.github/workflows/`.
- [ ] **Neon production compute:** Disable scale-to-zero on the production branch to avoid cold-start latency, and enable point-in-time recovery (PITR).
- [ ] **Compliance (ER-08):** Confirm Neon region, encryption, and data-processing agreements meet clinical/health data requirements before accepting real user data.
- [ ] **Health & monitoring:** Wire `GET /api/v1/health` to the platform healthcheck (`emergencyEngine` status, `audit` outbox backlog).
- [ ] **Graceful degradation:** Verify `safety/` still returns HTTP 200 urgent guidance even if the database, audit sink, or Gemini is degraded (ER-09, ENG-7.1).
