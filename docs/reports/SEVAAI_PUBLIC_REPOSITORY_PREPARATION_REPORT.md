# SevaAI — Public Repository Preparation Report

**Date:** 2026-12-16

## 1. Secret & Git Hygiene Audit
- **Owner-Reported Key Rotation:** The project owner reports that the Gemini API key has been rotated twice. *(Note: This rotation is owner-reported and was not independently verified inside Google AI Studio.)*
- **Secret Scan:** `gitleaks` is not installed on this host; a comprehensive PowerShell `Select-String` scan across all candidate repository files, hidden files, frontend assets, Docker context, and docs found **0** active secrets or private keys.
- **`.gitignore` Coverage:** Excludes `.env`, `.env.*` (except `!.env.example`), `.venv/`, `venv/`, `*.db`, `__pycache__/`, `sevaai/backend/data/pdfs/*.pdf`, `*.faiss`, and `metadata.json`.
- **Docker Context:** `sevaai/backend/.dockerignore` excludes `.venv/`, `*.db`, `.env`, `tests/`, `data/`, and `vector_store/`.

## 2. Runtime & Test Summary
- **Backend `pytest`:** **15/15 PASS** (mocked embeddings/AI + real `tesseract` OCR).
- **Playwright Browser Suite:** **70/70** viewport checks passed (0 overflow) + real Frontend ↔ FastAPI E2E passed. *(Chromium emulation only; not physical Android/iOS Safari hardware testing.)*
- **Docker / PostgreSQL:** **BLOCKED** locally (Docker Desktop daemon not running; Postgres port 5432 not listening; offline Postgres DDL `alembic upgrade head --sql` passed).

## 3. Initial Commit Readiness
- Root MIT `LICENSE` added.
- Excluded local `.env` and 4 bundled PDFs verified untouched on disk and excluded from Git staging.
- Ready for local initial commit: `chore: complete SevaAI MVP validation and release readiness` on branch `master`.
