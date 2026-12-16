# SevaAI — Deployment Validation Report

**Date:** 2026-12-16  
**Deployment Status:** **NOT DEPLOYED** (validation only; no cloud resources provisioned).

## 1. Configuration Audit
- **Render (`render.yaml` & `sevaai/backend/Dockerfile`):**
  - `rootDir: sevaai/backend`, `dockerfilePath: ./Dockerfile`, `healthCheckPath: /health`.
  - Persistent Disk `sevaai-data` mounted at `/var/data/sevaai`, with `PDF_DATA_DIR=/var/data/sevaai/pdfs` and `VECTOR_STORE_DIR=/var/data/sevaai/faiss_index` (**PASS** — uploads and FAISS survive restarts on single-node MVP).
  - Managed PostgreSQL (`sevaai-db`) wired to `DATABASE_URL`.
  - Startup CMD runs `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}` (**PASS**).
  - `.dockerignore` added to exclude `.venv/`, `*.db`, `.env`, and caches.
- **Vercel (`sevaai/frontend/vercel.json` & `config.js`):**
  - `cleanUrls: true` and security headers configured.
  - `config.js` defaults to `http://localhost:8000/api/v1` unless `window.SEVAAI_API_BASE_URL` is set — **owner must update `config.js` to the Render backend URL before Vercel deployment**.
- **CI (`.github/workflows/ci.yml`):**
  - Installs `tesseract-ocr`, `tesseract-ocr-hin`, `tesseract-ocr-mar`, installs `requirements-dev.txt`, runs `alembic upgrade head` and `pytest -v` offline without production secrets (**PASS**).

## 2. Local Runtime & Database Checks
- **Docker Build / Run:** **BLOCKED** (Docker Desktop daemon not running on host).
- **PostgreSQL:** **PASS (Offline DDL)** via `alembic upgrade head --sql`; **BLOCKED (Live Server)** because port 5432 is not listening locally.

## 3. Owner Deployment Checklist
1. Rotate exposed Gemini API key.
2. Push repository to GitHub (after resolving `LICENSE` and `data/pdfs/*.pdf` redistribution).
3. Deploy `render.yaml` Blueprint on Render; set `GEMINI_API_KEY` and `ALLOWED_ORIGINS` (exact Vercel URL).
4. Run `python -m app.cli create-admin --email <admin-email>` in Render Shell.
5. Update `sevaai/frontend/config.js` with the Render `/api/v1` URL and deploy `sevaai/frontend` to Vercel.
