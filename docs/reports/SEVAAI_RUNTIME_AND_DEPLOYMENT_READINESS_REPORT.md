# SevaAI — Runtime Validation & Deployment Readiness Report

**Date:** 2026-12-16
**Verified GitHub Actions Baseline:** `6b81f9af7ce05dfed0238669c6b23b4eb724b456` (`6b81f9a`)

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
| GitHub-hosted `SevaAI CI` (`compileall`, Alembic, `pytest`) | **PASS (17/17)** | Verified green on `ubuntu-latest` (`6b81f9a`) |
| GitHub-hosted `SevaAI Secret Scan` (`gitleaks v8.24.2`, `--log-opts="--all"`) | **PASS** | 9 commits scanned, 0 leaks (`6b81f9a`) |
| GitHub-hosted Docker verification (`UID 10001`, `/health`, `/health/ready`) | **PASS** | Verified green on `ubuntu-latest` (`6b81f9a`) |
| GitHub-hosted PostgreSQL verification (`postgres:16-alpine` + Alembic) | **PASS** | Verified green on `ubuntu-latest` (`6b81f9a`) |
| CPU embedding smoke test (`all-MiniLM-L6-v2` 384-dim + FAISS reload) | **PASS** | Verified green inside Linux Docker on `ubuntu-latest` (`6b81f9a`) |
| Live Gemini RAG | **NOT VERIFIED** | Pending owner live test per `LIVE_GEMINI_VERIFICATION_GUIDE.md` |
| Actual Render deployment | **NOT VERIFIED** | Blueprint ready; not deployed |
| Actual Render persistent disk permissions | **NOT VERIFIED** | Must be verified upon live Render deploy |

## 3. Owner Actions Required Before Production Go-Live
1. Deploy `render.yaml` Blueprint on Render (upgrade `sevaai-db` from `free` before 30-day expiry for lasting use); set `GEMINI_API_KEY` and `ALLOWED_ORIGINS`.
2. Bootstrap admin via Render Shell: `python -m app.cli create-admin --email <admin-email>`.
3. Deploy `sevaai/frontend` on Vercel with `SEVAAI_API_BASE_URL=https://<render-app>.onrender.com/api/v1`.
4. Verify Render persistent disk write permissions and execute [LIVE_GEMINI_VERIFICATION_GUIDE.md](../../sevaai/docs/LIVE_GEMINI_VERIFICATION_GUIDE.md) against the live backend.
