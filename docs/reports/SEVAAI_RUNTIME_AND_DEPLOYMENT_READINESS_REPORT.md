# SevaAI — Runtime Validation & Deployment Readiness Report

**Date:** 2026-12-16
**Verified GitHub Actions Baseline:** `dee76004e6701d6d6aa90680d9a5a3c5fc2b4eab`

## 1. Deployment Configuration & CI Hardening
- **`render.yaml` Model Drift Fixed:** Updated `GEMINI_MODEL` to `gemini-4-hydrogen` and `GEMINI_THINKING_LEVEL=medium`, guarded by `test_deployment_model_config_consistency`. Render Free PostgreSQL (`plan: free`) expires after 30 days.
- **Docker Security & CPU PyTorch (`sevaai/backend/Dockerfile` & CI):**
  - Dedicated non-root user `sevaai` (`UID 10001`, `GID 10001`), CPU-only `torch==2.6.0`, Tesseract `eng+hin+mar`, and `exec uvicorn`.
  - Docker CI volume permissions hardened from `chmod 777` to `chown -R 10001:10001` + `chmod -R 755`, with write verification on both `/var/data/sevaai/pdfs` and `/var/data/sevaai/faiss_index`.
  - Both `ci.yml` and `docker-postgres-validation.yml` align with CPU-only `torch==2.6.0` to avoid unnecessary CUDA downloads.
- **Vercel Frontend Config (`sevaai/frontend/generate-config.mjs`):**
  - Preserves `http://localhost:8000/api/v1` in local development when `SEVAAI_API_BASE_URL` is unset.
  - Fails Vercel/production builds (`VERCEL=1` or `VERCEL_ENV=production`) when `SEVAAI_API_BASE_URL` is missing, invalid, non-HTTPS, or `localhost`/loopback. Covered by `test_vercel_generate_config_local_and_production`.

## 2. Verification Results

| Check | Status | Details |
|---|---|---|
| GitHub-hosted `SevaAI CI` (`compileall`, Alembic, `pytest`) | **PASS** | Verified green on `ubuntu-latest` (`dee7600`) |
| GitHub-hosted `SevaAI Secret Scan` (Gitleaks full history) | **PASS** | Verified green on `ubuntu-latest` (`dee7600`) |
| GitHub-hosted Docker verification (`UID 10001`, `/health`, `/health/ready`) | **PASS** | Verified green on `ubuntu-latest` (`dee7600`) |
| GitHub-hosted PostgreSQL verification (`postgres:16-alpine` + Alembic) | **PASS** | Verified green on `ubuntu-latest` (`dee7600`) |
| CPU embedding smoke test (`all-MiniLM-L6-v2` 384-dim + FAISS reload) | **PASS** | Verified green inside Linux Docker on `ubuntu-latest` (`dee7600`) |
| Local `pytest` (including `test_vercel_generate_config_local_and_production`) | **PASS (17/17)** | Executed locally after final edits |
| Live Gemini RAG | **NOT VERIFIED** | Pending owner live test per `LIVE_GEMINI_VERIFICATION_GUIDE.md` |
| Actual Render deployment | **NOT VERIFIED** | Blueprint ready; not deployed |
| Actual Render persistent disk permissions | **NOT VERIFIED** | Must be verified upon live Render deploy |

## 3. Owner Actions Required Before Production Go-Live
1. Push commits to GitHub and confirm `.github/workflows/ci.yml`, `gitleaks.yml`, and `docker-postgres-validation.yml` pass on `ubuntu-latest`.
2. Deploy `render.yaml` Blueprint on Render (upgrade `sevaai-db` from `free` before 30-day expiry for lasting use); set `GEMINI_API_KEY` and `ALLOWED_ORIGINS`.
3. Bootstrap admin via Render Shell: `python -m app.cli create-admin --email <admin-email>`.
4. Deploy `sevaai/frontend` on Vercel with `SEVAAI_API_BASE_URL=https://<render-app>.onrender.com/api/v1`.
5. Execute [LIVE_GEMINI_VERIFICATION_GUIDE.md](../../sevaai/docs/LIVE_GEMINI_VERIFICATION_GUIDE.md) against the live backend.
