# SevaAI — Deployment Report

**Date:** 2026-12-16  
**Live Deployment Status:** **NOT DEPLOYED** (no paid cloud resources provisioned without owner authorization).

## 1. Selected Deployment Architecture
- **Frontend:** Vercel (`sevaai/frontend/`, configured via `sevaai/frontend/vercel.json`).
- **Backend:** Render Docker Web Service (`sevaai/backend/Dockerfile`, configured via `render.yaml`).
- **Relational Database:** Render Managed PostgreSQL (`sevaai-db` in `render.yaml`).
- **Durable File & Vector Storage:** Render Persistent Disk mounted at `/var/data/sevaai` (`PDF_DATA_DIR=/var/data/sevaai/pdfs`, `VECTOR_STORE_DIR=/var/data/sevaai/faiss_index`) to survive restarts and redeployments on a single-node MVP.

## 2. Outstanding Owner Actions to Go Live
1. Revoke/rotate the exposed Gemini API key and generate a fresh key.
2. Push the repository to GitHub (after reviewing bundled PDFs in `sevaai/backend/data/pdfs/`).
3. In Render, deploy the `render.yaml` Blueprint and set `GEMINI_API_KEY` and `ALLOWED_ORIGINS` (exact Vercel URL).
4. In Render Shell, run `python -m app.cli create-admin --email <admin-email>`.
5. In Vercel, deploy `sevaai/frontend/` and point `config.js` (`API_BASE_URL`) to the Render backend URL.
