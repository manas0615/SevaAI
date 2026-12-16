# SevaAI — Complete Technical Audit Report

**Audit Date:** 2026-12-16  
**Scope:** Full-repository, evidence-based technical audit (audit-only; no code or infrastructure modified).  
**Workspace Root:** `c:\Users\Dell\Desktop\SevaAI` (application codebase under `sevaai/`).

---

## 1. Executive Summary

SevaAI is currently an **early-stage local prototype**, not a production-ready or demonstrable MVP. While the repository contains a clean FastAPI skeleton, a local FAISS vector index pre-populated with 292 chunks from 4 PDFs, and 4 static HTML/CSS/JS pages, **the end-to-end user workflow is broken in multiple places**:

1. **Runtime & Environment Blockers:** There is no Git repository initialized, `sevaai/backend/venv/` contains only `pip 25.3` (no dependencies installed), and global Python lacks `email_validator` (blocking `app.main` import). There is no `.env.example` file, whereas `sevaai/backend/.env` and `run_backend.txt` contain live credentials/API keys.
2. **Critical RAG Pipeline Crash (`UnboundLocalError`):** In `sevaai/backend/app/rag/pipeline.py` (line 244), `latency_ms` is commented out, yet referenced at lines 255, 267, 305, and 319. Any `/api/v1/ask` request that retrieves ≥ 1 chunk will crash with `UnboundLocalError`.
3. **Frontend–Backend Disconnection:**
   - `sevaai/frontend/index.html` has a search bar (`#questionInput`, `#askButton`) that calls `updateDetailsUI()`, which targets `#eligibilityList`, `#documentsList`, and `#applyList`—elements that only exist on `scheme-details.html`, not `index.html`. Searching from the landing page renders nothing.
   - `register.html` and `login.html` prompt for a "Mobile number" (`<input type="tel">`), which `script.js` submits as `email` to `/api/v1/auth/register`—failing backend `EmailStr` validation (HTTP 422).
   - `script.js` sends `{"query": ..., "language": ...}` to `/api/v1/ask`, whereas `AskRequest` expects `target_language`, so language selection is silently ignored.
   - `scheme-details.html` tabs, Clear button, and `?category=` query parameters have no JavaScript handlers.
   - Citations (`data.sources`) and `answer.overview` are never rendered in the UI.
4. **Severe Documentation–Implementation Drift:** `file_structure.md` and `sevaai/docs/*` describe an AWS-native production architecture (ECS Fargate, AWS OpenSearch 1536-dim KNN, AWS S3, AWS Amplify, PostgreSQL, rate limiting, prompt-injection defense, and translation). In reality, all four files in `sevaai/infrastructure/` are 0 bytes, `sevaai/README.md` is 0 bytes, `s3_service.py` and `opensearch_service.py` do not exist, and the backend uses local FAISS + SQLite + no-op translation.
5. **Security & Public Release Blockers:** Live Gemini API keys are exposed in plaintext in `run_backend.txt` (lines 7 and 16), and `sevaai/backend/.env` is present in the workspace with `DEBUG=true`. CORS is hardcoded to `allow_origins=["*"]` with `allow_credentials=True` in `app/main.py` (line 27). Any authenticated user can overwrite the entire FAISS index via `POST /api/v1/documents/ingest`.

**Verdict:** The core FastAPI + Pydantic + SQLAlchemy + FAISS + `google-genai` structure is clean enough to retain and build upon for a local/single-node MVP, **provided** the critical bugs, frontend mismatches, security exposures, and missing document-management/testing layers are systematically addressed. It is **not ready** for public GitHub release or live demonstration.

---

## 2. Actual Technology Stack

| Layer | Documented (`sevaai/docs/*`, `file_structure.md`) | Actual Implementation |
|---|---|---|
| **Backend Framework** | FastAPI (async) | FastAPI `0.115.8` (sync endpoints), Uvicorn `0.34.0` |
| **Language / Runtime** | Python 3.11+ | Python 3.11.9 |
| **Database** | PostgreSQL (AWS RDS) | SQLite (`sqlite:///./sevaai.db` default in `config.py` & `.env`); `psycopg2-binary==2.9.10` in `requirements.txt` but unused |
| **Vector Store** | AWS OpenSearch (KNN, 1536-dim) | Local `faiss-cpu==1.10.0` (`IndexFlatIP`, 384-dim) + `metadata.json` |
| **Embeddings** | Unspecified / 1536-dim | `sentence-transformers==3.4.1` (`all-MiniLM-L6-v2`, 384-dim) |
| **LLM** | Unspecified | Google Gemini via `google-genai>=0.3.0` (`models/gemini-2.5-flash` in `.env`, `gemini-1.5-flash` default in `config.py`) |
| **PDF Parsing** | PyMuPDF | `PyMuPDF==1.25.3` (`fitz`) — plain text only |
| **Translation** | Field-by-field translation (EN, HI, MR) | `langdetect==1.0.9` for detection; `TranslationService.translate()` is a no-op stub |
| **Auth** | JWT (7-day expiry) | `python-jose` HS256 JWT (30-min default), `passlib` + `bcrypt` |
| **Frontend** | Static HTML/CSS/JS on AWS Amplify | Vanilla HTML5 / CSS3 / ES6+ (`sevaai/frontend/`), no build tool |
| **Infrastructure / IaC** | ECS Fargate, ECR, OpenSearch, S3 | `sevaai/backend/Dockerfile` only; all 4 files in `sevaai/infrastructure/` are empty (0 bytes) |
| **Tests** | Not specified | **None** (0 test files) |

---

## 3. Complete Repository Structure

```text
SevaAI/
├── file_structure.md                         # Outdated AWS target spec (193 lines)
├── run_backend.txt                           # Scratch notes with EXPOSED API keys (17 lines)
└── sevaai/
    ├── README.md                             # EMPTY (0 bytes)
    ├── setup_sevaai.ps1                      # PowerShell setup script (references .venv & .env.example)
    ├── backend/
    │   ├── .env                              # Local env file with secrets (DEBUG=true)
    │   ├── Dockerfile                        # Python 3.11-slim, copies app, data, vector_store
    │   ├── requirements.txt                  # 16 pinned/lower-bounded dependencies
    │   ├── venv/                             # Virtualenv with only pip 25.3 installed
    │   ├── data/pdfs/                        # 4 PDFs (health, natonal food security, scheme, students schlorship)
    │   ├── vector_store/faiss_index/         # Pre-built index.faiss (448KB) + metadata.json (292 chunks)
    │   └── app/
    │       ├── main.py                       # FastAPI init, CORS (*), router mounting, startup create_all
    │       ├── api/
    │       │   ├── __init__.py
    │       │   ├── ask.py                    # POST /api/v1/ask
    │       │   ├── auth.py                   # POST /register, POST /token, GET /me
    │       │   ├── documents.py              # POST /api/v1/documents/ingest
    │       │   ├── health.py                 # GET /health, GET /health/ready
    │       │   └── schemes.py                # UNUSED 5-line stub (ErrorResponse only)
    │       ├── core/
    │       │   ├── config.py                 # Pydantic BaseSettings
    │       │   ├── logging.py                # JSON structured logging
    │       │   ├── middleware.py             # RequestContextMiddleware (request_id, latency)
    │       │   └── security.py               # bcrypt + HS256 JWT
    │       ├── db/
    │       │   ├── database.py               # SQLAlchemy engine & SessionLocal
    │       │   └── migrations/__init__.py    # Empty (no Alembic or migrations)
    │       ├── models/
    │       │   ├── db_models.py              # User, QueryLog
    │       │   └── schemas.py                # Pydantic request/response schemas
    │       ├── rag/
    │       │   ├── embeddings.py             # SentenceTransformer wrapper
    │       │   ├── pipeline.py               # RagPipeline (BROKEN: latency_ms commented out)
    │       │   ├── prompt.py                 # DEAD CODE (never imported)
    │       │   ├── retriever.py              # FAISS search + threshold filter
    │       │   ├── safety.py                 # Minimal retrieval/empty-answer checks
    │       │   └── vector_store.py           # FaissVectorStore + local PDF directory ingest
    │       ├── services/
    │       │   ├── gemini_service.py         # Gemini generate_content wrapper
    │       │   └── translation_service.py    # langdetect + no-op translate()
    │       └── utils/
    │           ├── chunking.py               # fitz text extraction + word-based chunking
    │           └── validators.py             # normalize_whitespace + unused lexical_grounding_ratio
    ├── frontend/
    │   ├── config.js                         # Hardcoded http://localhost:8000/api/v1
    │   ├── index.html                        # Landing page + search bar + category cards
    │   ├── login.html                        # Mobile-labeled login form
    │   ├── register.html                     # Mobile-labeled register form
    │   ├── scheme-details.html               # Tabs for eligibility, documents, apply
    │   ├── script.js                         # API calls & DOM logic (partially broken)
    │   └── styles.css                        # 562 lines of styling
    ├── docs/                                 # 7 small design docs (outdated AWS specs)
    └── infrastructure/                       # 4 EMPTY files (0 bytes each)
```

---

## 4. Backend Audit

### Findings
- **[CRITICAL] `RagPipeline.ask()` crashes with `UnboundLocalError`** (`sevaai/backend/app/rag/pipeline.py:236-268, 305, 319`): Lines 236–244 are commented out, including `latency_ms = int((time.perf_counter() - started) * 1000)` on line 244. Whenever retrieval succeeds (`fallback` is False at line 181), `latency_ms` is unbound at lines 255, 267, 305, and 319.
- **[HIGH] Missing authorization on document ingestion** (`sevaai/backend/app/api/documents.py:30-42`): `POST /api/v1/documents/ingest` only checks `get_current_user`. Any registered user can trigger a full `overwrite=True` rebuild of the global FAISS index. There is no role/admin model (`User` has no `role` or `is_admin` column).
- **[HIGH] Case-sensitivity bug in user registration** (`sevaai/backend/app/api/auth.py:19-24`): Duplicate check queries `User.email == payload.email` (case-sensitive), while insert stores `payload.email.lower()`. Mixed-case duplicates bypass the 409 check and trigger an unhandled SQLAlchemy `IntegrityError` (HTTP 500).
- **[HIGH] No global exception handler / internal error leakage** (`sevaai/backend/app/api/ask.py:30`, `gemini_service.py:158`): `ask.py` exposes raw `{exc}` in HTTP 503 detail; `gemini_service.py` stores `f"gemini_error:{exc}"` in `reason` (logged to `QueryLog` and returned in `AskResponse.fallback_reason`).
- **[MEDIUM] Unused/dead code and unmounted router**:
  - `sevaai/backend/app/api/schemes.py` is a 5-line stub (`ErrorResponse`) never mounted in `main.py`.
  - `sevaai/backend/app/rag/prompt.py` (`build_messages`) is never imported; `gemini_service.py` uses a different inline prompt and JSON schema.
  - `sevaai/backend/app/utils/validators.py` (`lexical_grounding_ratio`) is imported in `safety.py:2` but never called.
- **[MEDIUM] Synchronous blocking I/O & singletons**: `RagPipeline()` in `ask.py:17` and `EmbeddingService()`/`FaissVectorStore()` in `documents.py:21-27` are separate `@lru_cache` singletons. If `documents/ingest` updates `FaissVectorStore` in `documents.py`, `ask.py`'s `RagPipeline.retriever.vector_store` still holds the stale in-memory FAISS index until server restart!
- **[LOW] `deprecated` `on_event("startup")`** (`sevaai/backend/app/main.py:51`): Uses FastAPI's deprecated `@app.on_event("startup")` instead of `lifespan`.

---

## 5. Frontend Audit

- **[HIGH] Landing page search (`index.html`) produces no visible output**: `script.js:170-194` binds `#askButton` to `callAskAPI()` and passes the result to `updateDetailsUI(answer)` (`script.js:124-164`). `updateDetailsUI` writes to `#eligibilityList`, `#documentsList`, and `#applyList`, which do not exist in `index.html`.
- **[HIGH] Registration & Login field mismatch**: `register.html:26-27` and `login.html:29-30` label the input "Mobile number" (`type="tel"` on register), and `script.js:67` sends `{ email: mobile, password }`. Backend `UserCreate` (`schemas.py:13`) requires `email: EmailStr`, rejecting phone numbers with HTTP 422.
- **[HIGH] Request payload key mismatch in `/ask`**: `script.js:104-107` sends `{ query, language }`, while backend `AskRequest` (`schemas.py:33-36`) expects `target_language` (and `extra="ignore"` is default in Pydantic v2, so `language` is silently dropped).
- **[HIGH] Citations & Overview discarded**: `callAskAPI` (`script.js:117`) returns `data.answer` only, ignoring `data.sources` (document name, page number, score, excerpt), `data.answer.overview`, and `data.answer.source`.
- **[HIGH] Broken/missing interactive controls on `scheme-details.html` & `index.html`**:
  - `.tab` buttons (`scheme-details.html:59-63`), `#clearButton` (line 55), and `?category=` URL parameters (lines 98, 107, 116 of `index.html`) have no JS handlers in `script.js`.
  - `#voiceBtn` and `#schemeFile` on `index.html:68-82` have no JS handlers.
  - No document upload, document library, or admin management UI exists.
- **[MEDIUM] Missing auth state & error handling**: No logout button, no logged-in indicator, and `await response.json()` in `script.js` (`35, 72, 110`) lacks `try/catch` for network/500 errors.

---

## 6. RAG Architecture Audit

Tracing the actual pipeline:
1. **Document Input → Extraction** (`app/utils/chunking.py:17-27`): Uses `fitz.open()` + `page.get_text("text")`. Works only for text-selectable digital PDFs. No OCR, no table extraction, no scanned PDF fallback, no header/footer removal.
2. **Chunking** (`app/utils/chunking.py:30-62`): Splits by whitespace (`text.split()`), labeling word counts as `chunk_size_tokens=500, chunk_overlap_tokens=100`. Because 500 words ≈ 650–700 wordpiece tokens and `all-MiniLM-L6-v2` truncates at 256 tokens, **over half of each chunk is silently truncated during embedding**.
3. **Metadata & Provenance** (`app/rag/vector_store.py:121-128`): Stores only `doc_id` (filename stem, e.g., `"natonal food security"`), `chunk_id`, `page_number`, `text`, and `source_path` (raw local path).
4. **Embeddings & Vector Storage** (`app/rag/embeddings.py`, `vector_store.py`): `all-MiniLM-L6-v2` (384-dim, normalized) into `faiss.IndexFlatIP` + `metadata.json`. Pre-built index contains 292 vectors across 4 PDFs.
5. **Retrieval** (`app/rag/retriever.py`): Cosine similarity (via normalized IP) with `similarity_threshold=0.35` and `top_k=8`. No hybrid/keyword search, no metadata filtering, no deduplication.
6. **Generation & Safety** (`app/rag/pipeline.py`, `gemini_service.py`, `safety.py`):
   - **Broken** due to `latency_ms` `UnboundLocalError` (`pipeline.py:244`).
   - Generation grounding check (`should_fallback_for_generation`) is commented out in `pipeline.py:236-242` and is a stub in `safety.py:13-16`.
   - `TranslationService.translate()` (`translation_service.py:24-28`) is a no-op stub, yet `AskMeta` falsely sets `translated_query=True` / `translated_response=True` whenever language ≠ `en`.
   - **Prompt Injection Risk:** Raw PDF text is interpolated directly into the `prompt` string in `gemini_service.py:102-103` without delimiter isolation or instruction-hierarchy separation.
7. **Citations**: `pipeline.py:230-233` checks that LLM-returned `source` chunk IDs are a non-empty subset of retrieved `chunk_id`s, which is a good baseline check, but `sources` are never rendered by the frontend.

---

## 7. Government Document Ingestion Audit

- **Sources:** Local directory scan (`settings.pdf_data_dir`) only via `POST /api/v1/documents/ingest`. No file upload endpoint, no URL ingestion, no portal connectors.
- **Metadata:** Only `doc_id` (filename stem), `chunk_id`, `page_number`, and `source_path` exist. **Missing:** title, issuing authority, department, scheme/policy name, jurisdiction, category, language, publication/effective/updated dates, official source URL, document identifier, SHA-256 checksum, version, and ingestion timestamp.
- **PDF Processing:** Digital text PDFs only (`fitz`). **Missing:** OCR (Tesseract/PaddleOCR/Cloud), Hindi/regional-language script verification, table extraction, malformed PDF quarantine, and streaming/async processing for large PDFs.
- **Reliability:** `ingest_pdf_directory(..., overwrite=True)` wipes and rebuilds the entire index synchronously in the HTTP request thread. **Missing:** duplicate detection, versioning, incremental add/delete, background job queue, status tracking, and retry handling. Also, `documents.py` and `ask.py` hold separate `FaissVectorStore` instances in memory—ingesting does not refresh `ask.py`'s in-memory index!
- **Security:** No file-size limit, no MIME/magic-byte validation, no path-traversal protection (if upload is added), no SSRF/allowlist (if URL ingestion is added), no admin-only upload permission, and no prompt-injection sanitization.

---

## 8. Database and Storage Audit

- **Relational DB (`app/db/database.py`, `app/models/db_models.py`):** SQLAlchemy 2.0 with `User` and `QueryLog` tables. Configured for SQLite (`sqlite:///./sevaai.db`) in `.env` and `config.py`. `Base.metadata.create_all(bind=engine)` runs on startup (`main.py:53`). `app/db/migrations/__init__.py` is empty—no Alembic migrations exist. Note `QueryLog.response_payload` uses `JSON` and `User.id` is `String(36)`.
- **Vector Storage:** Only local FAISS (`index.faiss` + `metadata.json`) is implemented. OpenSearch and Qdrant are **not** present in code (`opensearch-index-config.json` is 0 bytes). This avoids multi-vector-DB redundancy, which is good for an MVP, but local FAISS is single-process and not persisted in DB—leading to potential inconsistency between `QueryLog` / future `Document` DB records and `index.faiss`.
- **File Storage:** Local filesystem (`sevaai/backend/data/pdfs/`). S3 is not implemented.

---

## 9. AI Integration Audit

- **Provider & Models:** `google-genai` SDK (`GeminiService` in `app/services/gemini_service.py`) and `sentence-transformers` (`all-MiniLM-L6-v2` in `app/rag/embeddings.py`).
- **Configuration Mismatch:** `config.py:41` defaults to `gemini-1.5-flash`, while `.env` sets `GEMINI_MODEL=models/gemini-2.5-flash`.
- **Resilience & Cost:** `client.models.generate_content` (`gemini_service.py:107-113`) has no timeout, no retry/exponential backoff, no rate limiting, and no token-usage tracking. `max_context_chars=12000` bounds input size, but there is no per-user quota or cost cap.
- **Privacy:** User queries and retrieved document chunks are sent to Google Gemini API. No PII redaction is performed before sending queries.

---

## 10. Security Audit

| Severity | Finding | Location | Impact | Remediation |
|---|---|---|---|---|
| **CRITICAL** | Exposed Gemini API keys in plaintext | `run_backend.txt:7, 16` | Unauthorized API usage / billing | Revoke/rotate keys immediately; delete `run_backend.txt` |
| **CRITICAL** | Local `.env` with live secrets & `DEBUG=true` in workspace; no `.gitignore` or `.env.example` | `sevaai/backend/.env`, `sevaai/` | High risk of committing secrets to GitHub | Add `.gitignore` (`.env`, `venv/`, `*.db`), create `.env.example`, rotate keys |
| **HIGH** | Wildcard CORS with credentials | `sevaai/backend/app/main.py:25-31` | Overly permissive cross-origin access | Use `settings.allowed_origins` from `config.py` |
| **HIGH** | Missing authorization on `/documents/ingest` | `sevaai/backend/app/api/documents.py:30-32` | Any user can wipe/rebuild vector index | Add `role` / `is_admin` check (`require_admin`) |
| **HIGH** | Weak default `SECRET_KEY` (`"change-me"`) | `sevaai/backend/app/core/config.py:28` | JWT forgery if env var omitted | Fail fast in non-dev if `SECRET_KEY` is missing/default |
| **HIGH** | No rate limiting on `/auth/token`, `/register`, `/ask` | `sevaai/backend/app/api/*` | Brute-force & LLM cost exhaustion | Add `slowapi` or reverse-proxy rate limiting |
| **MEDIUM** | Prompt injection via retrieved document text | `sevaai/backend/app/services/gemini_service.py:102-103` | Untrusted PDF text could hijack LLM output | Delimit context as untrusted data; strengthen system prompt |
| **MEDIUM** | Internal exception details returned in API responses | `ask.py:30`, `gemini_service.py:158` | Information disclosure | Return generic error codes/messages; log details server-side |

---

## 11. Testing and Execution Verification

- **Existing Test Suites:** **0 tests** exist in the repository (no `tests/` directory, no `pytest` in `requirements.txt`).
- **Verification Commands Executed:**

| Check | Command | Status | Observed Result |
|---|---|---|---|
| Backend syntax compile | `.\venv\Scripts\python.exe -m compileall app` | **PASS** | Compiled `app/main.py`, `app/rag/pipeline.py`, `app/rag/safety.py`, `app/services/gemini_service.py` with exit code 0. |
| FAISS index inspection | `.\venv\Scripts\python.exe -c "import json; meta=json.load(...)"` | **PASS** | `metadata.json` has 292 chunks across 4 docs (`health`, `natonal food security`, `scheme`, `students schlorship`). |
| Venv dependency check | `.\venv\Scripts\python.exe -m pip list` | **FAIL** | Only `pip 25.3` installed; `requirements.txt` not installed. |
| Backend app import (venv) | `.\venv\Scripts\python.exe -c "from app.main import app"` | **BLOCKED** | `ModuleNotFoundError: No module named 'fastapi'`. |
| Backend app import (global Python) | `python -c "from app.main import app"` | **BLOCKED** | `ImportError: email-validator is not installed`. |
| Live API / RAG / Frontend E2E | — | **NOT RUN** | Blocked by missing dependencies and `latency_ms` `UnboundLocalError` in `pipeline.py`. |

---

## 12. Deployment and Infrastructure Audit

- **Docker (`sevaai/backend/Dockerfile`):** Builds `python:3.11-slim` with `build-essential`, installs `requirements.txt`, copies `app`, `data`, `vector_store`, and runs `uvicorn app.main:app --host 0.0.0.0 --port 8000`. Note: baking `data/` and `vector_store/` into the image means updates require image rebuilds unless mounted as volumes.
- **Infrastructure (`sevaai/infrastructure/`):** All 4 files (`deployment-guide.md`, `ecr-build-push.sh`, `ecs-task-definition.json`, `opensearch-index-config.json`) are **0 bytes**.
- **Setup Script (`sevaai/setup_sevaai.ps1`):** Expects `.env.example` (which does not exist—script will throw on line 37!) and creates `.venv` (while `backend/venv` already exists).
- **Observability:** JSON structured logging (`app/core/logging.py`) and request ID/latency middleware (`app/core/middleware.py`) are implemented, plus `/health` and `/health/ready`. No metrics, error tracking (e.g., Sentry), or CI/CD workflows exist.

---

## 13. Documentation Audit

- `sevaai/README.md`: **Empty (0 bytes)**.
- `file_structure.md` & `sevaai/docs/*`: **Severely outdated / misleading**. They document AWS OpenSearch, AWS S3, AWS Amplify, PostgreSQL, `/api/ask`, `/api/auth/login`, and `schemes.py`, none of which match the actual local FAISS + SQLite + `/api/v1/*` codebase.

---

## 14. GitHub Public Release Readiness

**Status: NOT READY (CRITICAL BLOCKERS)**
1. **No `.git` repository or `.gitignore`:** Initializing Git right now would stage `sevaai/backend/.env` (live secrets), `run_backend.txt` (exposed Gemini API keys), `sevaai/backend/venv/`, and `__pycache__/`.
2. **Exposed Secrets:** `run_backend.txt` lines 7 & 16 and `sevaai/backend/.env`.
3. **Empty `README.md` & inaccurate `docs/`:** Visitors would be misled about architecture and setup.
4. **Broken `setup_sevaai.ps1`:** Fails immediately due to missing `.env.example`.
5. **Missing `LICENSE`, `CONTRIBUTING.md`, and sample/test data policy:** Unclear licensing of the 4 bundled PDFs (`health.pdf`, `natonal food security.pdf`, `scheme.pdf`, `students schlorship.pdf`).

---

## 15. Screenshot and Demonstration Readiness

Only 2 of 10 target screens (`login.html` and `register.html` static layouts) render cleanly as static HTML, and **0 end-to-end workflows** can be legitimately demonstrated today because:
- `index.html` search renders nothing.
- `register.html` / `login.html` reject mobile numbers.
- `scheme-details.html` tabs, Clear, and category routing do not work.
- `/api/v1/ask` crashes on `latency_ms`.
- Document upload, processing status, document library, citation view, and admin management do not exist.

See [SEVAAI_SCREENSHOT_AND_DEMO_PLAN.md](file:///c:/Users/Dell/Desktop/SevaAI/docs/audit/SEVAAI_SCREENSHOT_AND_DEMO_PLAN.md) for the full breakdown.
