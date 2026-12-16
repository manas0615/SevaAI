# SevaAI — Final Release Readiness Report *(Historical Snapshot)*

> **Note:** This snapshot predates the root MIT `LICENSE` creation and the hardening/Gitleaks campaign. For the current authoritative status, see [SEVAAI_FINAL_HARDENING_AND_VALIDATION_REPORT.md](SEVAAI_FINAL_HARDENING_AND_VALIDATION_REPORT.md).

**Date:** 2026-12-16  
**Final Verdict:** **CONDITIONALLY READY** (not `RELEASE READY` until external owner actions and Docker/PostgreSQL live-runtime checks are completed).

---

## 1. Executive Assessment
The SevaAI codebase, test suite, security controls, and documentation have been independently validated. Core backend APIs, database migrations, 4-level AI fallback, prompt-injection defenses, SSRF/upload controls, authentication UI, responsive design (70/70 viewport checks), and real Frontend ↔ FastAPI E2E integration all **PASS** in local verification.

However, **SevaAI cannot be classified as `RELEASE READY` today** due to specific unverified/blocked external gates and pending owner actions:
1. **Owner Key Rotation & Git History:** Previously exposed Gemini API keys (audit-identified in removed `run_backend.txt`) require manual revocation/rotation in Google AI Studio.
2. **Bundled PDF Licensing:** All 4 PDFs in `sevaai/backend/data/pdfs/` lack explicit redistribution licenses in their metadata/first pages and require owner review before public GitHub release.
3. **Repository License:** No `LICENSE` file exists yet (requires owner licensing decision).
4. **Live Runtime Blockers on Current Windows Host:**
   - **Docker Desktop daemon** is not running (`open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`), blocking local Docker build/container runtime verification.
   - **PostgreSQL server** is not listening on port 5432 locally (`NOT_LISTENING`), so live PostgreSQL execution was not run (offline PostgreSQL DDL via `alembic upgrade head --sql` **PASSED**).
   - **Windows Application Control (`WinError 4551`)** blocks `torch_python.dll` in `.venv`, so live `SentenceTransformer` embeddings and live Gemini E2E could not execute on this Windows host.
5. **Physical Device Testing:** Playwright Chromium emulation verified 10 viewports, which is **not** equivalent to physical Android/iOS Safari hardware testing.

---

## 2. Defects Discovered & Fixed During Validation
1. **Interrupted Ingestion Job Recovery (`HIGH`):** `lifespan` in `sevaai/backend/app/main.py` previously did not recover `Document`/`IngestionJob` rows left in `pending`/`processing` after a crash or restart. **Fixed** by adding `recover_interrupted_jobs()` in `ingestion_service.py` and invoking it on startup, with regression test `test_faiss_persistence_across_restart_and_interrupted_job_recovery`.
2. **Dense/Multilingual Chunk Token Overflow Risk (`MEDIUM`):** Word-count-only chunking (`<= 160` words) could exceed 256 wordpiece tokens for dense/numeric or non-ASCII text. **Fixed** by enforcing a 900-character ceiling in `chunk_pages()` (`chunking.py`), with regression test `test_chunking_enforces_char_ceiling`.
3. **Missing `.dockerignore` (`LOW`):** Added `sevaai/backend/.dockerignore` to keep `.venv/`, `*.db`, `.env`, and caches out of Docker build contexts.

---

## 3. Summary of Verification Outcomes
- **Backend (`pytest`):** **15/15 PASS** (SQLite + mocked embeddings/Gemini + real `tesseract` OCR).
- **Alembic Migrations:** **PASS** on live SQLite (`upgrade head`) and **PASS** for PostgreSQL DDL generation (`upgrade head --sql`).
- **Frontend ↔ Backend Real E2E (Playwright Chromium):** **PASS** (register, login, `/auth/me`, `/documents`, non-admin 403 guard on `admin.html`, logout).
- **Responsive & Auth UI (Playwright Chromium):** **PASS** (70/70 page/viewport checks with 0 horizontal overflow across 10 viewports including `844x390` landscape).
- **Docker Build / Live PostgreSQL / Live `torch` & Gemini:** **BLOCKED** on current host (Docker daemon stopped, Postgres 5432 not listening, Windows App Control `WinError 4551`, pending key rotation).
