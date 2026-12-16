# SevaAI — Runtime Validation & Deployment Readiness Report

**Date:** 2026-12-16
**Baseline Commit:** `9a8fbeb`

## 1. Deployment Configuration Fixes
- **`render.yaml` Model Drift Fixed:** Updated `GEMINI_MODEL` from `models/gemini-2.5-flash` to `gemini-4-hydrogen` and added `GEMINI_THINKING_LEVEL=medium`, matching `config.py` and `.env.example`. Added `test_deployment_model_config_consistency` to detect future drift automatically.
- **Render Free PostgreSQL Expiry:** `render.yaml` uses `plan: free` for `sevaai-db`. Render Free PostgreSQL databases expire after 30 days; the owner must upgrade `plan` before a lasting deployment.
- **Docker Security & CPU PyTorch (`sevaai/backend/Dockerfile`):**
  - Added dedicated non-root user `sevaai` (`UID 10001`, `GID 10001`).
  - Configured writable `/app` and `/var/data/sevaai` directories (`chmod 755`, owned by `10001:10001`).
  - Installed CPU-only `torch==2.6.0` (`--index-url https://download.pytorch.org/whl/cpu`) prior to `requirements.txt` to avoid pulling CUDA libraries.
  - Updated `CMD` to `exec uvicorn` for clean `SIGTERM` handling.
- **Vercel Frontend Config (`sevaai/frontend/`):**
  - Added `generate-config.mjs` and updated `vercel.json` (`buildCommand: "node generate-config.mjs"`) so setting `SEVAAI_API_BASE_URL` in Vercel generates `config.js` at build time while local dev continues using `http://localhost:8000/api/v1`.

## 2. Verification Results

| Check | Status | Details |
|---|---|---|
| `python -m compileall -q app` | **PASS** | Clean compilation |
| `python -m pytest -v` | **PASS (16/16)** | Includes `test_deployment_model_config_consistency` |
| `node generate-config.mjs` | **PASS** | Preserves `config.js` locally when `SEVAAI_API_BASE_URL` unset |
| Gitleaks on `render.yaml` & `docker-postgres-validation.yml` | **PASS** | 0 leaks found |
| Local Docker Build (`sevaai-backend:hardened`) | **BLOCKED (Host Network)** | Docker Desktop daemon running (`29.9.3`), but outbound `apt-get` inside container stalled (`>300s` on `deb.debian.org`); full Linux Docker + CPU `all-MiniLM-L6-v2` + PostgreSQL 16 verification automated in `.github/workflows/docker-postgres-validation.yml` |
| Local Live PostgreSQL Integration | **BLOCKED (Host)** | Port 5432 not listening locally; automated in `.github/workflows/docker-postgres-validation.yml` (`postgres:16-alpine` + `tests/postgres_integration_smoke.py`) |
| Live CPU `SentenceTransformer` (`all-MiniLM-L6-v2`) | **BLOCKED (Host)** | Windows `WinError 4551` on `torch_python.dll`; automated in `tests/runtime_embedding_smoke.py` inside Linux Docker CI |
| Live Gemini 4 Hydrogen Full RAG | **NOT RUN (Pending Owner)** | Manual verification procedure documented in `sevaai/docs/LIVE_GEMINI_VERIFICATION_GUIDE.md` |

## 3. Owner Actions Required Before Production Go-Live
1. Push commits to GitHub and confirm `.github/workflows/ci.yml`, `gitleaks.yml`, and `docker-postgres-validation.yml` pass on `ubuntu-latest`.
2. Deploy `render.yaml` Blueprint on Render (upgrade `sevaai-db` from `free` before 30-day expiry for lasting use); set `GEMINI_API_KEY` and `ALLOWED_ORIGINS`.
3. Bootstrap admin via Render Shell: `python -m app.cli create-admin --email <admin-email>`.
4. Deploy `sevaai/frontend` on Vercel with `SEVAAI_API_BASE_URL=https://<render-app>.onrender.com/api/v1`.
5. Execute [LIVE_GEMINI_VERIFICATION_GUIDE.md](../../sevaai/docs/LIVE_GEMINI_VERIFICATION_GUIDE.md) against the live backend.
