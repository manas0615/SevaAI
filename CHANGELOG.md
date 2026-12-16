# Changelog

## [Unreleased] — MVP Campaign
### Added
- Relational `Document` and `IngestionJob` models with Alembic migration (`0001_initial_schema`).
- Admin-only PDF upload (`/api/v1/documents/upload`), SSRF-safe URL import (`/api/v1/documents/ingest-url`), metadata update, reprocess, and vector-cleanup deletion endpoints.
- Token-aware chunking, table extraction, repeated header/footer stripping, and `pytesseract` OCR fallback.
- Prompt-injection delimiters, citation verification, bounded Gemini retries, and rate limiting.
- Completed frontend pages: Landing/Assistant, Scheme Details, Document Library, Citizen Dashboard, and Admin Console.
- Render Blueprint (`render.yaml`), Vercel config (`vercel.json`), Docker OCR support, and GitHub Actions CI.
- Automated `pytest` suite covering auth, RBAC, uploads, SSRF, OCR, RAG grounding, and security headers.

### Fixed
- `RagPipeline.ask()` `UnboundLocalError` on `latency_ms`.
- Case-insensitive email duplicate check in `/api/v1/auth/register`.
- Shared `FaissVectorStore` lifecycle across `/ask` and `/documents`.
- Frontend/backend contract mismatches (`target_language`, Email auth fields, citation rendering, tab switching).
- CORS wildcard and raw exception detail leakage.

### Release Validation & Stabilization
- Added `recover_interrupted_jobs()` in `app/main.py` lifespan to mark stale `pending`/`processing` documents and jobs as `failed` on server restart.
- Enforced a 900-character ceiling per chunk in `app/utils/chunking.py` so dense/multilingual text remains within 256-token embedding limits.
- Added `sevaai/backend/.dockerignore` to exclude `.venv/`, `*.db`, `.env`, and caches from Docker build context.
- Added regression tests for FAISS reload persistence across restart, interrupted-job recovery, and chunk character bounds (15/15 pytest passing), plus real Frontend + FastAPI Backend Playwright E2E verification.

### Close-Out & Model Integration
- Updated default model configuration to `gemini-4-hydrogen` with `GEMINI_THINKING_LEVEL=medium` via `ThinkingConfig` and `HttpOptions(timeout>=10000ms)` in `GeminiService`.
- Excluded unverified bundled sample PDFs (`sevaai/backend/data/pdfs/*.pdf`) and sample FAISS indexes from Git tracking via `.gitignore` while preserving local files.
- Added close-out reports for model integration, bundled PDF licensing, source-code license decision, and public repository preparation.

### Public Repository Hardening & CI Repair
- Fixed GitHub Actions CI `ModuleNotFoundError: No module named 'app'` by switching to `python -m alembic upgrade head`, `python -m pytest -v`, explicit `PYTHONPATH`, and `actions/checkout@v7` + `actions/setup-python@v7`.
- Added `.github/workflows/gitleaks.yml` (`gitleaks/gitleaks-action@v3`) and `.gitleaksignore` for 2 verified test-fixture placeholders after running full-history Gitleaks `v8.24.2` scans.
- Renamed `chunk_pages()` parameters (`chunk_size_words`, `chunk_overlap_words`, `max_chars=900`) and updated docs to accurately describe word/character-bounded chunking.
- Expanded bundled PDF rights review (`SEVAAI_BUNDLED_DOCUMENT_LICENSING_REVIEW.md`) and added `SEVAAI_GITLEAKS_AUDIT_REPORT.md` and `SEVAAI_FINAL_HARDENING_AND_VALIDATION_REPORT.md`.

### Runtime Validation & Deployment Readiness
- Fixed `render.yaml` `GEMINI_MODEL` drift (`gemini-4-hydrogen` + `GEMINI_THINKING_LEVEL=medium`) and added `test_deployment_model_config_consistency` (16/16 `pytest` passing).
- Hardened `sevaai/backend/Dockerfile` with non-root user `sevaai` (`UID 10001`), CPU-only `torch==2.6.0`, and `exec uvicorn` for graceful shutdown.
- Added `.github/workflows/docker-postgres-validation.yml`, `tests/runtime_embedding_smoke.py`, and `tests/postgres_integration_smoke.py`.
- Added reproducible Vercel build-time config (`sevaai/frontend/generate-config.mjs` + `vercel.json`) and `sevaai/docs/LIVE_GEMINI_VERIFICATION_GUIDE.md`.
