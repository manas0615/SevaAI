# SevaAI

**A document-grounded GovTech assistant for government scheme information.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115.8-009688)

An AI-powered platform that helps users explore government scheme information through document ingestion, OCR, vector retrieval, source-backed answers, and resilient AI-provider fallbacks.

![SevaAI Landing Page](docs/assets/screenshots/01-landing-desktop.png)

---

## Problem Statement

Eligibility rules, required documents, and application steps for public welfare schemes are scattered across lengthy PDF circulars and notifications. General-purpose chatbots often hallucinate policy requirements when asked about official schemes.

SevaAI addresses this by letting authorized administrators build a verified PDF corpus—complete with issuing authority, category, and source URL metadata—and enabling citizens to ask natural-language questions answered strictly from retrieved passages with page-level citations.

---

## Verified Features

- **Authentication & RBAC:** Email/password registration and login (`bcrypt`, HS256 JWT), logout, current-user profile, and `admin` role enforcement (`require_admin`) with CLI admin bootstrapping.
- **Controlled Document Ingestion:** Admin-only PDF upload (20 MB limit, MIME and `%PDF-` magic-byte checks, SHA-256 deduplication) and SSRF-protected official URL import (`.gov.in` / `.nic.in` allowlist, private/loopback/link-local IP blocking, redirect validation).
- **PDF Extraction, OCR & Chunking:** Page-by-page PyMuPDF (`fitz`) extraction, table extraction, repeated header/footer stripping, Tesseract OCR fallback for scanned pages, and word/character-bounded chunking (`<= 160` words, `<= 900` chars; model-specific 256-token budget verification outstanding).
- **Vector Retrieval & Lifecycle:** Thread-safe shared `FaissVectorStore` (`IndexFlatIP` + `metadata.json`) supporting incremental indexing, metadata filtering, reprocessing with version bumps, and vector cleanup on deletion.
- **Grounded RAG & 4-Level AI Fallback:** `gemini-4-hydrogen` primary generation with `<untrusted_document_context>` prompt-injection boundaries, retrieved `chunk_id` citation verification, optional OpenAI-compatible secondary provider, **extractive document fallback**, and safe unavailable fallback.
- **Health & Readiness Separation:** `/health` reports process liveness; `/health/ready` reports database, vector store, and AI provider status independently.
- **Responsive Frontend:** Vanilla HTML/CSS/JS interface tested across 10 desktop, tablet, and mobile viewports with collapsible mobile navigation and distinct extractive-fallback UI states.

---

## Screenshots

| Grounded Answer & Citations (`1366 × 768`) | Extractive Fallback (`390 × 844` Mobile) |
|---|---|
| ![Grounded Answer](docs/assets/screenshots/06-ai-grounded-answer.png) | ![Extractive Fallback Mobile](docs/assets/screenshots/07-extractive-fallback-mobile.png) |

| Admin Ingestion Console (`1366 × 768`) | Mobile Document Library (`390 × 844`) |
|---|---|
| ![Admin Console](docs/assets/screenshots/09-admin-console-desktop.png) | ![Document Library Mobile](docs/assets/screenshots/08-document-library-mobile.png) |

See the full [Screenshot Gallery](docs/SCREENSHOT_GALLERY.md) for all 9 captures (landing, login, registration, mobile navigation, grounded answer, extractive fallback, document library, and admin console).

---

## Technical Stack

| Layer | Technology (Verified Versions) |
|---|---|
| **Backend API** | Python 3.11+, FastAPI `0.115.8`, Uvicorn `0.34.0`, Pydantic `2.10.6` |
| **ORM & Migrations** | SQLAlchemy `2.0.38`, Alembic `1.14.1` (`psycopg2-binary 2.9.10`) |
| **Databases** | SQLite (verified local dev/tests); PostgreSQL (configured deployment target; live server integration unverified locally) |
| **Vector Store & Embeddings** | `faiss-cpu 1.10.0` (`IndexFlatIP`), `sentence-transformers 3.4.1` (`all-MiniLM-L6-v2`, 384-dim) |
| **PDF & OCR** | `PyMuPDF 1.25.3`, `pytesseract 0.3.13` + Tesseract OCR |
| **AI Providers** | `google-genai 2.8.0` (`gemini-4-hydrogen`, `thinking_level=medium`); optional OpenAI-compatible HTTP provider via `httpx` |
| **Frontend** | Static HTML5, CSS3, ES6+ JavaScript |
| **Testing** | `pytest 8.3.5`, Playwright (Chromium) |

---

## Installation and Quickstart

### Prerequisites
- Python **3.11+**
- **Tesseract OCR** binary on `PATH` (optional for digital PDFs; required for scanned-PDF OCR fallback)

### 1. Clone and Install Backend Dependencies
```powershell
git clone <repository-url>
cd SevaAI

# Windows automated setup (creates .venv, copies .env.example -> .env, installs requirements.txt)
.\sevaai\setup_sevaai.ps1 -InstallOnly
```
Or manually on Linux/macOS:
```bash
cd sevaai/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

### 2. Configure Environment & Initialize Database
Edit `sevaai/backend/.env` and set a strong `SECRET_KEY` (≥32 characters in production) and your `GEMINI_API_KEY`.

```bash
cd sevaai/backend
alembic upgrade head
python -m app.cli create-admin --email admin@example.com --name "SevaAI Admin"
```

### 3. Run Backend & Frontend Locally
```bash
# Terminal 1 — Backend
cd sevaai/backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 — Frontend
cd sevaai/frontend
python -m http.server 3000
```
- **Frontend:** `http://localhost:3000`
- **OpenAPI Docs:** `http://localhost:8000/docs`

### 4. Upload Permitted Documents (Clean Install)
No sample PDFs are bundled in Git. After signing in as the admin user you created above, open `http://localhost:3000/admin.html` to upload permitted government PDFs or import from allowlisted `.gov.in` / `.nic.in` URLs.

### 5. Run Tests
```bash
cd sevaai/backend
pytest -v
```
Automated backend tests mock embeddings and AI providers so CI runs offline without API charges.

---

## Environment Variables

Defined in [`sevaai/backend/app/core/config.py`](sevaai/backend/app/core/config.py) and [`sevaai/backend/.env.example`](sevaai/backend/.env.example):

| Variable | Purpose | Required | Default | Sensitive |
|---|---|---|---|---|
| `APP_NAME` | FastAPI application title | Optional | `SevaAI` | No |
| `ENVIRONMENT` | Runtime environment (`development`, `test`, `production`) | Optional | `development` | No |
| `DEBUG` | Enable debug mode | Optional | `false` | No |
| `API_PREFIX` | API route prefix | Optional | `/api/v1` | No |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins | Optional | `http://localhost:3000,http://localhost:8000` | No |
| `SECRET_KEY` | JWT signing key (≥32 chars enforced in `production`) | **Required (Prod)** | `change-me` | **Yes** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT expiration in minutes | Optional | `30` | No |
| `HOST` / `PORT` | Server bind host and port | Optional | `0.0.0.0` / `8000` | No |
| `LOG_LEVEL` | Logging verbosity | Optional | `INFO` | No |
| `DATABASE_URL` | SQLAlchemy DB URL | Optional (Dev) | `sqlite:///./sevaai.db` | **Yes (Prod)** |
| `PDF_DATA_DIR` | Directory for uploaded PDFs | Optional | `data/pdfs` | No |
| `VECTOR_STORE_DIR` | Directory for FAISS index & metadata | Optional | `vector_store/faiss_index` | No |
| `MAX_UPLOAD_SIZE_MB` | Maximum PDF upload size (MB) | Optional | `20` | No |
| `ALLOWED_INGEST_DOMAINS` | Comma-separated URL ingest domain allowlist | Optional | `.gov.in,.nic.in` | No |
| `EMBEDDING_MODEL` | SentenceTransformer model name | Optional | `all-MiniLM-L6-v2` | No |
| `VECTOR_DIMENSION` | Embedding vector dimension | Optional | `384` | No |
| `CHUNK_SIZE_WORDS` / `CHUNK_OVERLAP_WORDS` | Word bounds for chunking (plus 900-char cap) | Optional | `160` / `35` | No |
| `OCR_ENABLED` / `OCR_LANGUAGES` | Enable Tesseract OCR fallback & language packs | Optional | `true` / `eng+hin+mar` | No |
| `GEMINI_API_KEY` | Google Gemini API key | **Required (AI)** | `None` | **Yes** |
| `GEMINI_MODEL` | Primary Gemini model identifier | Optional | `gemini-4-hydrogen` | No |
| `GEMINI_THINKING_LEVEL` | Gemini thinking level (`low`, `medium`, `high`, `xhigh`) | Optional | `medium` | No |
| `GEMINI_TIMEOUT_SECONDS` / `GEMINI_MAX_RETRIES` | Provider timeout (min 10s enforced) & transient retries | Optional | `30` / `2` | No |
| `SECONDARY_AI_BASE_URL` / `SECONDARY_AI_API_KEY` / `SECONDARY_AI_MODEL` | Optional OpenAI-compatible secondary provider | Optional | `None` | **Yes (Key)** |
| `SIMILARITY_THRESHOLD` / `TOP_K` / `MIN_CONTEXT_CHUNKS` / `MAX_CONTEXT_CHARS` | Retrieval filtering & context budget | Optional | `0.35` / `8` / `1` / `12000` | No |
| `STRICT_RAG` / `FALLBACK_MESSAGE` | Grounding enforcement & fallback text | Optional | `true` / standard message | No |
| `RATE_LIMIT_AUTH_PER_MINUTE` / `RATE_LIMIT_ASK_PER_MINUTE` | Per-IP sliding-window rate limits | Optional | `20` / `30` | No |
| `TRANSLATION_PROVIDER` / `DEFAULT_LANGUAGE` / `SUPPORTED_LANGUAGES` | Language handling (`local` or `gemini`) | Optional | `local` / `en` / `en,hi,mr` | No |

---

## AI Fallback Behavior

SevaAI implements a four-level fallback hierarchy in [`pipeline.py`](sevaai/backend/app/rag/pipeline.py):

1. **Level 1 — Primary Provider (`gemini-4-hydrogen`):** Attempts structured JSON generation with bounded retries only on transient errors (`rate_limited`, `service_unavailable`, `network_error`, `timeout`) and zero retries on permanent failures (`auth_error`, `quota_exhausted`, `unsupported_model`).
2. **Level 2 — Optional Secondary Provider:** If `SECONDARY_AI_*` is configured, attempts generation and marks `provider_status="degraded"`.
3. **Level 3 — Extractive Document Fallback:** If AI providers fail and relevant passages were retrieved, returns `status="extractive_fallback"` with `ai_generated=false`, displaying verified excerpts, document titles, page numbers, and official URLs without inventing eligibility or application steps.
4. **Level 4 — Safe Unavailable Response:** If no relevant passages exist, returns `status="fallback"`, `success=false`, and empty sources.

---

## Security and Privacy

- **Access Control:** `bcrypt` password hashing, HS256 JWTs, per-IP rate limiting, strict CORS allowlisting, and `require_admin` RBAC on all document mutations.
- **Upload & SSRF Controls:** 20 MB upload cap, MIME + `%PDF-` magic-byte checks, filename sanitization, SHA-256 deduplication, domain allowlisting (`.gov.in`, `.nic.in`), private/loopback/link-local IP blocking, and non-following redirect validation. *(Residual risk: DNS-rebinding TOCTOU between DNS check and HTTP fetch.)*
- **Prompt Injection & Citations:** System instructions are separated from `<untrusted_document_context>` delimiters, and cited `chunk_id`s are validated against retrieved chunks.
- **Query Logging:** `QueryLog` stores operational telemetry (`query_length`, similarity scores, latency) rather than raw query text.

---

## Limitations and Verification Status

- **MVP Status:** SevaAI is an early-release MVP and has **no** live production deployment.
- **GitHub-Hosted Linux CI Verification (baseline `3592b07`):**
  - **SevaAI CI (`pytest` + Alembic SQLite + `compileall`):** **PASS**
  - **GitHub-hosted Docker verification (non-root `UID 10001`, CPU-only PyTorch, `/health`, `/health/ready`):** **PASS**
  - **GitHub-hosted PostgreSQL verification (`postgres:16-alpine` + Alembic + `postgres_integration_smoke.py`):** **PASS**
  - **CPU embedding smoke test (`all-MiniLM-L6-v2` 384-dim + FAISS reload inside Linux Docker):** **PASS**
  - **Secret Scan:** Previous `gitleaks-action` run passed on `3592b07` but scanned only 1 commit (`--log-opts=-1`). Updated `.github/workflows/gitleaks.yml` to run pinned `gitleaks v8.24.2` with `--log-opts="--all"`; full-history scan is **PASS locally** (all commits scanned, 0 leaks) and **pending GitHub-hosted re-run** on push.
- **Not Yet Verified:**
  - **Live Gemini RAG:** **NOT VERIFIED** (basic `gemini-4-hydrogen` text generation succeeded locally in 2673 ms, while structured RAG hit a transient `503` and exercised Level 3 fallback; `gemini-4-neon` was blocked by `429` quota).
  - **Actual Render deployment & Render persistent disk permissions:** **NOT VERIFIED** (configured in `render.yaml`, not yet deployed).
- **Multilingual & Device Testing:** Tesseract OCR (`eng` verified in tests) and language detection are implemented, but full Hindi/Marathi end-to-end QA is not yet verified. Browser tests ran in Playwright Chromium emulation (70/70 viewport checks, 0 overflow), which is not equivalent to physical Android or iOS Safari device testing.

---

## Documentation

Browse the full [Documentation Hub (Diátaxis)](docs/README.md):
- [System Architecture & C4 Diagrams](sevaai/docs/ARCHITECTURE_AND_C4.md)
- [Government Document Ingestion & OCR Guide](sevaai/docs/INGESTION_AND_OCR_GUIDE.md)
- [RAG Pipeline, 4-Level Fallback & Citations](sevaai/docs/RAG_AND_CITATIONS.md)
- [API Specification](sevaai/docs/API_SPEC.md)
- [Testing & Troubleshooting Guide](sevaai/docs/TESTING_AND_TROUBLESHOOTING.md)
- [Demo Video Script](docs/DEMO_SCRIPT.md) · [Contributing](CONTRIBUTING.md) · [Security Policy](SECURITY.md) · [Changelog](CHANGELOG.md)
