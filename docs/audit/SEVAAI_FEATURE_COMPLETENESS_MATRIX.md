# SevaAI — Feature Completeness Matrix

**Status Legend:**
- **IMPLEMENTED AND VERIFIED:** Code exists and was executed/verified in this audit.
- **IMPLEMENTED BUT UNVERIFIED:** Code exists, looks complete, but could not be executed at runtime due to missing dependencies/environment blockers.
- **PARTIALLY IMPLEMENTED:** Skeleton or subset exists, but key requirements or wiring are missing.
- **BROKEN:** Code exists but fails due to a confirmed bug or contract mismatch.
- **MISSING:** No implementation exists.

| Feature | Current Status | Evidence | Problem | Required Work | Priority |
|---|---|---|---|---|---|
| **Backend Syntax & Project Layout** | IMPLEMENTED AND VERIFIED | `sevaai/backend/app/**/*.py` (`compileall` passed) | `venv/` is empty; `schemes.py` & `prompt.py` are dead code | Install dependencies in `.venv`, remove/wire dead modules | CRITICAL |
| **Health & Readiness Endpoints** | IMPLEMENTED BUT UNVERIFIED | `sevaai/backend/app/api/health.py` | Not runnable until `requirements.txt` installed | Verify `/health` & `/health/ready` in CI/local test | HIGH |
| **User Registration & Login (Backend)** | PARTIALLY IMPLEMENTED | `sevaai/backend/app/api/auth.py`, `core/security.py` | Case-sensitive duplicate check (`auth.py:19`); no `role` / `is_admin`; no rate limiting | Lowercase email before check; add `role` field; add rate limiting | HIGH |
| **User Registration & Login (Frontend)** | BROKEN | `login.html:29-30`, `register.html:26-27`, `script.js:67` | UI asks for "Mobile number", sends as `email`, failing backend `EmailStr` (422) | Align UI & schema to Email (or add phone auth); add logout & auth state | HIGH |
| **RAG Question Answering (`/api/v1/ask`)** | BROKEN | `sevaai/backend/app/rag/pipeline.py:244,255,267,305,319` | `latency_ms` is commented out, causing `UnboundLocalError` on any query with ≥1 hit | Restore `latency_ms` calculation; add error handling & unit/integration tests | CRITICAL |
| **Frontend Search & Answer Rendering** | BROKEN | `index.html:56-93`, `script.js:104-194` | `index.html` lacks `#eligibilityList`/`#documentsList`/`#applyList`; sends `language` instead of `target_language`; discards `overview` & `sources` | Fix payload key (`target_language`), render structured answer + citations on `index.html` & `scheme-details.html` | CRITICAL |
| **Scheme Details Tabs & Category Routing** | BROKEN | `scheme-details.html:59-96`, `index.html:98,107,116` | `.tab` buttons, `#clearButton`, and `?category=` params have no JS handlers | Implement tab switching, clear button, and category initialization in `script.js` | HIGH |
| **Citation Verification & UI Rendering** | PARTIALLY IMPLEMENTED | `pipeline.py:230-233`, `schemas.py:39-45` | Backend validates chunk IDs, but frontend discards `data.sources` and `answer.source` | Render clickable source cards with doc title, page number, score, and excerpt | HIGH |
| **Hallucination / Grounding Safety** | PARTIALLY IMPLEMENTED | `safety.py:1-16`, `pipeline.py:236-242` | `should_fallback_for_generation` is commented out; `lexical_grounding_ratio` unused; no prompt-injection defense | Enable grounding check; isolate retrieved text as untrusted data in prompt | HIGH |
| **Multilingual Translation** | BROKEN / STUB | `translation_service.py:24-28`, `pipeline.py:303-304` | `translate()` is a no-op returning input unchanged, while `AskMeta` claims `translated_*=True` | Integrate real translation (or Gemini-based translation) or fix `AskMeta` flags | MEDIUM |
| **PDF Text Extraction & Chunking** | PARTIALLY IMPLEMENTED | `app/utils/chunking.py:17-62` | `fitz` text-only; 500-word chunks (~700 tokens) exceed `all-MiniLM-L6-v2` 256-token limit | Reduce chunk size to ≤200 words (~256 tokens) or switch embedding model; add OCR & table support | HIGH |
| **Government Document Ingestion (Upload/URL)** | MISSING | `app/api/documents.py:30-42` | Only local-folder bulk `overwrite=True` ingest exists; no upload, no URL ingest, no admin check | Build `POST /documents/upload`, `GET /documents`, `DELETE /documents/{id}`, admin RBAC, validation | HIGH |
| **Government Document Metadata & Versioning** | MISSING | `app/rag/vector_store.py:121-128`, `db_models.py` | No `Document` DB table; missing authority, department, dates, checksum, URL, version | Add `Document` SQLAlchemy model + Alembic; store SHA-256 checksum & gov metadata | HIGH |
| **OCR & Multilingual/Scanned PDF Support** | MISSING | `app/utils/chunking.py` | No OCR for scanned PDFs; no Hindi/regional script verification | Add OCR pipeline (e.g., `pytesseract` / `pdf2image` or cloud OCR) for low-text pages | MEDIUM |
| **Vector Store Sync (Ingest ↔ Ask)** | BROKEN | `ask.py:17`, `documents.py:26` | Separate `@lru_cache` `FaissVectorStore` instances; ingest doesn't update `/ask` index | Share a single managed `VectorStore` dependency or reload on index version change | HIGH |
| **Database Migrations** | MISSING | `app/db/migrations/__init__.py` | Empty folder; relies on `Base.metadata.create_all` | Initialize Alembic and create initial migration | MEDIUM |
| **AWS OpenSearch / S3 / Infrastructure** | MISSING | `sevaai/infrastructure/*` (all 0 bytes) | Documented in `docs/`, but 0% implemented | Decide: keep local FAISS+Postgres for MVP, or implement OpenSearch/S3 | MEDIUM |
| **Rate Limiting & Security Hardening** | MISSING | `main.py:27`, `config.py:28` | CORS `*` with credentials; weak default `SECRET_KEY`; exposed keys in `run_backend.txt` | Rotate keys, add `.gitignore` + `.env.example`, fix CORS, add rate limiting | CRITICAL |
| **Automated Tests** | MISSING | Entire repo | 0 unit, integration, API, or frontend tests | Add `pytest` suite (auth, RAG with mocked LLM, ingestion, API contract) | HIGH |
| **Documentation & GitHub Readiness** | BROKEN / MISSING | `sevaai/README.md` (0 bytes), `sevaai/docs/*` | Empty README; outdated docs; no `.gitignore`; no `LICENSE` | Write accurate README, update docs, add `.gitignore`, `.env.example`, `LICENSE` | HIGH |
