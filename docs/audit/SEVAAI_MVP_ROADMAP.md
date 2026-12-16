# SevaAI — MVP Implementation Roadmap

This roadmap is tailored to the actual state of `sevaai/`. Rather than chasing premature AWS OpenSearch/S3 complexity before the core product works, it stabilizes the **FastAPI + PostgreSQL/SQLite + FAISS + Gemini + Static/Modernized Frontend** stack into a secure, testable, demonstrable MVP first, with clean interfaces for future cloud scaling.

---

### Package 00: Secret Remediation, Repo Cleanup & Environment Stabilization
- **Objective:** Eliminate exposed credentials, establish Git hygiene, and make local setup reproducible.
- **Current Situation:** No `.git` or `.gitignore`; `run_backend.txt` exposes Gemini API keys; `sevaai/backend/.env` has live secrets; `.env.example` is missing (breaking `setup_sevaai.ps1`); `backend/venv/` is empty.
- **Missing Functionality:** `.gitignore`, `.env.example`, working `setup_sevaai.ps1`, dependency installation.
- **Dependencies:** None (must be executed first).
- **Files Likely Affected:** `.gitignore`, `run_backend.txt` (remove), `sevaai/backend/.env.example`, `sevaai/setup_sevaai.ps1`, `sevaai/infrastructure/*` (remove empty placeholders or populate later).
- **Implementation Tasks:**
  1. Revoke/rotate all exposed Gemini API keys and delete `run_backend.txt`.
  2. Initialize Git with a strict `.gitignore` (`.env`, `venv/`, `.venv/`, `*.db`, `__pycache__/`, `*.pyc`).
  3. Create `sevaai/backend/.env.example` with safe placeholder values and update `setup_sevaai.ps1` to match `.venv`.
  4. Install `requirements.txt` into `.venv` and verify `uvicorn app.main:app` boots.
- **Acceptance Criteria:** Clean `git status` with zero secrets; fresh setup via `setup_sevaai.ps1` starts `/health` with HTTP 200.
- **Required Automated Tests:** Smoke test importing `app.main` and hitting `GET /health`.
- **Risks:** Accidentally committing `.env` if `.gitignore` is incomplete.

---

### Package 01: Backend Core Fixes & API Contract Stabilization
- **Objective:** Fix the `UnboundLocalError` crash, dead code, singleton desync, and auth edge cases.
- **Current Situation:** `pipeline.py:244` (`latency_ms`) is commented out; `auth.py:19` has a case-sensitive email check; `ask.py` and `documents.py` hold separate `FaissVectorStore` instances; `schemes.py` and `prompt.py` are dead code; `main.py` hardcodes `allow_origins=["*"]`.
- **Missing Functionality:** Shared vector store lifecycle, global exception handler, case-insensitive auth check, CORS from config.
- **Dependencies:** Package 00.
- **Files Likely Affected:** `app/rag/pipeline.py`, `app/api/auth.py`, `app/api/ask.py`, `app/api/documents.py`, `app/main.py`, `app/rag/prompt.py`, `app/api/schemes.py`.
- **Implementation Tasks:**
  1. Restore `latency_ms` in `pipeline.py` and clean up commented-out blocks.
  2. Fix `auth.py` to normalize `payload.email.lower()` before duplicate lookup.
  3. Unify `FaissVectorStore` and `EmbeddingService` as shared app-state/dependency instances so ingestion immediately updates `/ask` retrieval.
  4. Replace `allow_origins=["*"]` in `main.py` with `settings.allowed_origins`; replace `@app.on_event("startup")` with `lifespan`.
  5. Add global exception handler so raw `{exc}` strings are not leaked in API responses.
  6. Remove dead `schemes.py` / `prompt.py` or wire them intentionally.
- **Acceptance Criteria:** `/api/v1/auth/register`, `/token`, `/me`, and `/api/v1/ask` execute end-to-end without 500s.
- **Required Automated Tests:** Unit/API tests for `register` (case-insensitivity), `token`, `ask` (mocked Gemini), and `FaissVectorStore` reload after ingest.
- **Risks:** Concurrent requests during FAISS index swap if not protected by a lock.

---

### Package 02: Database & Storage Stabilization
- **Objective:** Introduce proper schema migrations and a `Document` metadata table to track ingested government documents.
- **Current Situation:** `Base.metadata.create_all` creates `users` and `query_logs` in SQLite; `app/db/migrations/` is empty; no `documents` table exists.
- **Missing Functionality:** Alembic migrations, `Document` and `IngestionJob` models, PostgreSQL verification.
- **Dependencies:** Package 01.
- **Files Likely Affected:** `app/models/db_models.py`, `app/db/database.py`, `app/db/migrations/`, `requirements.txt` (add `alembic`).
- **Implementation Tasks:**
  1. Initialize Alembic under `app/db/migrations/` and generate baseline migration for `users` and `query_logs`.
  2. Add `Document` model (id, title, authority, department, scheme_name, jurisdiction, category, language, source_url, file_hash, status, chunk_count, created_at, updated_at).
  3. Support both SQLite (local dev) and PostgreSQL (production) cleanly.
- **Acceptance Criteria:** `alembic upgrade head` creates all tables cleanly on a fresh DB.
- **Required Automated Tests:** Migration smoke test on SQLite and schema constraint tests.
- **Risks:** SQLite vs PostgreSQL type differences (`JSON`, `UUID` vs `String(36)`).

---

### Package 03: Government Document Ingestion & Lifecycle
- **Objective:** Replace blind local-folder `overwrite=True` ingestion with controlled upload, deduplication, status tracking, and deletion.
- **Current Situation:** Only `POST /api/v1/documents/ingest` exists, open to any logged-in user, wiping `index.faiss` each run.
- **Missing Functionality:** `POST /documents/upload`, `GET /documents`, `DELETE /documents/{id}`, SHA-256 deduplication, file validation, incremental vector updates, admin-only RBAC.
- **Dependencies:** Package 01, Package 02.
- **Files Likely Affected:** `app/api/documents.py`, `app/rag/vector_store.py`, `app/models/schemas.py`, `app/core/security.py`.
- **Implementation Tasks:**
  1. Add `role` (`user` / `admin`) to `User` and `require_admin` dependency.
  2. Implement `POST /api/v1/documents/upload` (multipart PDF upload with size limit, MIME/magic-byte check, path sanitization, SHA-256 dedup, metadata form fields).
  3. Implement `GET /api/v1/documents` (list with status/metadata) and `DELETE /api/v1/documents/{id}` (remove DB record, PDF file, and rebuild/remove FAISS vectors via `IndexIDMap2` or clean rebuild).
  4. Move heavy ingestion to `BackgroundTasks` (or worker) with `processing`/`indexed`/`failed` status in DB.
- **Acceptance Criteria:** Admin can upload a PDF with gov metadata, see `indexed` status, query it immediately, and delete it with vector cleanup.
- **Required Automated Tests:** Upload validation tests (oversized, non-PDF, duplicate hash), RBAC 403 test for non-admin, delete + search verification.
- **Risks:** FAISS `IndexFlatIP` does not support in-place deletion without `IndexIDMap2` or index rebuild.

---

### Package 04: PDF Processing, Chunking & Multilingual Support
- **Objective:** Fix chunk-size truncation, add OCR fallback for scanned PDFs, and implement real translation (or honest language handling).
- **Current Situation:** `chunking.py` creates 500-word (~700-token) chunks that exceed `all-MiniLM-L6-v2`'s 256-token window; no OCR; `TranslationService.translate()` is a no-op stub.
- **Missing Functionality:** Token-aware chunking (≤200 words / 256 tokens), OCR fallback for image-only pages, real translation for EN/HI/MR.
- **Dependencies:** Package 03.
- **Files Likely Affected:** `app/utils/chunking.py`, `app/services/translation_service.py`, `app/rag/pipeline.py`, `requirements.txt`.
- **Implementation Tasks:**
  1. Adjust chunk size/overlap to fit `all-MiniLM-L6-v2` (e.g., 180 words / 40 overlap) or switch to a 512-token multilingual embedding model (`paraphrase-multilingual-MiniLM-L12-v2`).
  2. Detect low-text PDF pages (`len(text) < 30`) and run OCR fallback (`pytesseract` + `fitz` pixmap) when Tesseract is available, recording extraction warnings otherwise.
  3. Implement actual translation (e.g., via Gemini structured translation or local MT) or remove misleading `translated_query`/`translated_response` flags.
- **Acceptance Criteria:** Chunks fit within model max tokens; scanned PDFs yield text when OCR is enabled; HI/MR queries return actual HI/MR responses.
- **Required Automated Tests:** Chunk length unit tests, empty/scanned PDF handling tests, translation output tests.
- **Risks:** Tesseract binary dependency in Docker/Windows environments.

---

### Package 05: RAG Grounding, Prompt-Injection Defense & Citation Verification
- **Objective:** Enforce strict grounding, protect against untrusted PDF prompt injection, and validate citations.
- **Current Situation:** `should_fallback_for_generation` is commented out; `lexical_grounding_ratio` is unused; raw PDF text is interpolated directly into the Gemini prompt.
- **Missing Functionality:** Prompt-injection delimiters, active grounding/abstention verification, Gemini retry/timeout handling.
- **Dependencies:** Package 01, Package 04.
- **Files Likely Affected:** `app/services/gemini_service.py`, `app/rag/safety.py`, `app/rag/pipeline.py`.
- **Implementation Tasks:**
  1. Wrap retrieved context in clear `<retrieved_document_data>` delimiters and instruct Gemini to treat it strictly as untrusted data.
  2. Add request timeout and bounded retry/backoff in `GeminiService`.
  3. Re-enable and refine `should_fallback_for_generation` (using `lexical_grounding_ratio` or structured claim-source checks) and ensure `AskResponse.sources` accurately maps to cited chunks.
- **Acceptance Criteria:** Out-of-domain queries trigger `fallback` cleanly; injected instructions inside PDFs do not override JSON format or system rules.
- **Required Automated Tests:** Prompt-injection regression test, low-similarity fallback test, invalid-citation fallback test.
- **Risks:** Overly strict lexical overlap thresholds could reject valid paraphrased or translated answers.

---

### Package 06: Frontend Completion & UI/UX Alignment
- **Objective:** Fix all broken frontend–backend contracts and build missing answer, citation, and document-management views.
- **Current Situation:** `index.html` search renders nothing; `login`/`register` ask for mobile instead of email; `script.js` sends `language` instead of `target_language`; `scheme-details.html` tabs/clear/category params are unwired; citations are discarded; no upload/library UI exists.
- **Missing Functionality:** Answer + citation cards on `index.html` and `scheme-details.html`, working tabs, email-based auth UI + logout, document library & admin upload UI.
- **Dependencies:** Package 01, Package 03, Package 05.
- **Files Likely Affected:** `frontend/index.html`, `frontend/login.html`, `frontend/register.html`, `frontend/scheme-details.html`, `frontend/script.js`, `frontend/styles.css`, plus new `frontend/documents.html` (or admin panel).
- **Implementation Tasks:**
  1. Fix auth forms to use Email + Password (matching `EmailStr`), add logout button and logged-in user badge.
  2. Fix `callAskAPI` to send `target_language` and handle HTTP/network errors gracefully with loading/empty/error states.
  3. Render `overview`, `eligibility`, `documents`, `next_steps`, and clickable `sources` (document name, page number, score, excerpt) on both `index.html` and `scheme-details.html`.
  4. Wire `scheme-details.html` tabs, Clear button, and `?category=` query param; remove or disable non-functional `#voiceBtn` / `#schemeFile` prototypes.
  5. Add a Document Library & Admin Upload page connected to `/api/v1/documents`.
- **Acceptance Criteria:** Full citizen flow (register → login → ask → view grounded answer + citations) and admin flow (upload PDF → see status → query → delete) work in browser.
- **Required Automated Tests:** End-to-end browser/Playwright smoke tests or API-contract checks.
- **Risks:** CORS or token-expiry UX issues if 401 responses aren't handled with a clean redirect.

---

### Package 07: Security Hardening & Rate Limiting
- **Objective:** Protect auth, LLM endpoints, and uploads against abuse and misconfiguration.
- **Current Situation:** No rate limiting; weak default `SECRET_KEY="change-me"`; `DEBUG=true` in `.env`.
- **Missing Functionality:** Per-IP/user rate limiting, startup secret validation in production, security headers.
- **Dependencies:** Package 01, Package 03.
- **Files Likely Affected:** `app/core/config.py`, `app/main.py`, `app/core/middleware.py`, `requirements.txt`.
- **Implementation Tasks:**
  1. Fail fast on startup if `ENVIRONMENT == "production"` and `SECRET_KEY == "change-me"` or `DEBUG == True`.
  2. Add rate limiting (`slowapi` or middleware) on `/auth/token`, `/auth/register`, and `/api/v1/ask`.
  3. Add standard security headers (`X-Content-Type-Options`, `X-Frame-Options`, etc.).
- **Acceptance Criteria:** Excessive requests return HTTP 429; production config rejects default `SECRET_KEY`.
- **Required Automated Tests:** Rate-limit 429 test; startup config validation test.
- **Risks:** In-memory rate limiter resets on restart (acceptable for single-node MVP).

---

### Package 08: Automated Testing & CI/CD
- **Objective:** Establish a reliable `pytest` suite and GitHub Actions CI pipeline.
- **Current Situation:** 0 tests; no CI/CD.
- **Dependencies:** Packages 01–07.
- **Implementation Tasks:** Create `backend/tests/` (`test_auth.py`, `test_rag_pipeline.py`, `test_documents.py`, `test_health.py`), add `pytest` + `httpx` to dev requirements, and add `.github/workflows/ci.yml` running lint + tests on PRs.
- **Acceptance Criteria:** `pytest` passes in CI without external network/Gemini calls (mocked LLM).

---

### Package 09: Deployment, Documentation & Public GitHub Release
- **Objective:** Make the repo accurate, well-documented, and safe to publish.
- **Current Situation:** `sevaai/README.md` is empty; `sevaai/docs/*` describe unimplemented AWS services; `sevaai/infrastructure/*` are 0 bytes; no `LICENSE`.
- **Dependencies:** Packages 00–08.
- **Implementation Tasks:**
  1. Write a comprehensive `README.md` (architecture, local setup, Docker Compose, API overview, limitations, screenshots).
  2. Update `sevaai/docs/*` to reflect the actual implementation (and clearly separate future AWS roadmap from current MVP).
  3. Add `docker-compose.yml` (Backend + PostgreSQL + Frontend) and remove/populate empty `infrastructure/` files.
  4. Add `LICENSE` and `CONTRIBUTING.md`, and verify no secrets or copyrighted/private PDFs are committed.
- **Acceptance Criteria:** Clean clone + `docker compose up` or `setup_sevaai.ps1` works out of the box; zero secrets in Git history.
