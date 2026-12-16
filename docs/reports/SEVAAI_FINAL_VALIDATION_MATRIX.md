# SevaAI — Final Validation Matrix

| Feature / Component | Verification Method | Result | Evidence | Remaining Limitation |
|---|---|---|---|---|
| **Python Compilation (`compileall`)** | `python -m compileall -q app` | **PASS** | Exit code 0 across `app/` | None |
| **Backend Unit & Integration Tests** | `python -m pytest -v` | **PASS** | 15/15 passed in 13.59s | Uses mocked `EmbeddingService` & `GeminiService` |
| **Alembic SQLite Migration** | `alembic upgrade head` | **PASS** | Applied `0001_initial_schema` | None |
| **Alembic PostgreSQL DDL** | `alembic upgrade head --sql` (`postgresql+psycopg2`) | **PASS** | Valid Postgres DDL generated | Live Postgres server not running locally (**BLOCKED**) |
| **FAISS Persistence & Crash Recovery** | `test_faiss_persistence_across_restart_and_interrupted_job_recovery` | **PASS** | Reloaded `FaissVectorStore` from disk; recovered stale `processing` job | Tested with deterministic embeddings |
| **AI 4-Level Fallback & Failure Classifier** | `test_ai_fallback.py` (3 tests) | **PASS** | Verified Levels 1–4, no-retry on auth/quota/404, bounded retry on 429/503/timeout | Live Gemini API not called (**BLOCKED** pending key rotation) |
| **Health vs AI Readiness Separation** | `test_readiness_separates_app_health_from_ai_provider` | **PASS** | `/health` ok; `/health/ready` reports DB, FAISS, AI separately | None |
| **RAG Grounding, Citations & Prompt Injection** | `test_rag_pipeline.py` (3 tests) | **PASS** | Grounded citations, fabricated-ID rejection, prompt-injection isolation, 900-char ceiling | Mocked LLM |
| **PDF Upload, Dedup, SSRF & Tesseract OCR** | `test_documents.py` (5 tests) | **PASS** | Magic-byte, 409 dedup, SSRF IP/domain block, real `tesseract` OCR | DNS-rebinding TOCTOU documented as residual risk |
| **Auth, RBAC, CORS & Security Headers** | `test_auth.py`, `test_security_and_config.py` | **PASS** | Case-insensitive register, 403 non-admin, prod `SECRET_KEY` guard, headers | None |
| **Real Frontend ↔ Backend E2E** | Playwright Chromium (`e2e_real.mjs`) + Uvicorn | **PASS** | Real register, login, `/auth/me`, `/documents`, `admin.html` guard, logout | AI `/ask` E2E tested with mocked API (`torch` blocked on host) |
| **Responsive UI & Mobile Nav** | Playwright Chromium (`run_tests.mjs`) | **PASS** | 70/70 checks (7 pages × 10 viewports), 0 overflow, 9 screenshots | Chromium emulation only; not physical Android/iOS Safari |
| **Docker Build & Container Runtime** | `docker info` | **BLOCKED** | Docker Desktop daemon not running on host | Must run in CI or when Docker Desktop is started |
