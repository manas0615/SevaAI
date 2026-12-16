# SevaAI — GovTech RAG Document Intelligence Platform

SevaAI is a retrieval-grounded GovTech question-answering platform that enables citizens and administrators to interact with official government schemes, notifications, circulars, and guidelines with **verifiable page-level citations** and **strict abstention** when evidence is insufficient.

---

## Architecture Overview (C4 Container View)

```mermaid
flowchart LR
    Citizen["Citizen / Admin Browser"] -->|"HTTPS / Static HTML+JS (Vercel)"| Frontend["SevaAI Frontend (sevaai/frontend)"]
    Frontend -->|"REST JSON + Bearer JWT (/api/v1/*)"| Backend["FastAPI Backend (sevaai/backend on Render)"]
    Backend -->|"SQLAlchemy + Alembic"| DB["SQLite (Dev) / PostgreSQL (Prod)"]
    Backend -->|"IndexFlatIP + metadata.json"| FAISS["FAISS Vector Store (Persistent Disk)"]
    Backend -->|"PDF Storage + PyMuPDF + Tesseract OCR"| Storage["Local / Persistent Disk PDFs"]
    Backend -->|"Grounded JSON Generation"| Gemini["Google Gemini API"]
```

---

## Key Capabilities

- **Government Document Ingestion:** Admin-only PDF upload (MIME, `%PDF-` magic bytes, 20 MB limit, SHA-256 deduplication) and SSRF-protected official URL import (`.gov.in` / `.nic.in` allowlist, private/loopback IP blocking, redirect validation).
- **PDF Extraction & OCR:** Page-by-page extraction with PyMuPDF (`fitz`), table extraction, repeated header/footer stripping, and `pytesseract` OCR fallback for scanned pages (`eng+hin+mar`).
- **Token-Aware Chunking & Shared Vector Lifecycle:** Word-bounded chunks (`<= 160` words) preserving `doc_id`, `version`, and `page_number` in a thread-safe shared `FaissVectorStore` with clean deletion and version replacement.
- **Grounded RAG & Prompt-Injection Defense:** System instructions separated from `<untrusted_document_context>` delimiters, strict JSON output validation, chunk-ID citation verification, and automatic abstention on low similarity or fabricated citations.
- **Authentication & RBAC:** `bcrypt` password hashing, HS256 JWT tokens, `user` / `admin` roles, rate limiting, and CLI admin bootstrapping (`python -m app.cli create-admin`).
- **Complete Frontend:** Landing/AI Assistant, Scheme Details with tabs, Document Library with provenance viewer, Citizen Dashboard, and Admin Document & Ingestion Console.

---

## Quickstart (Local Development)

### 1. Configure Environment
```powershell
.\sevaai\setup_sevaai.ps1 -InstallOnly
```
Edit `sevaai/backend/.env` and set `SECRET_KEY` (≥32 chars) and `GEMINI_API_KEY`.

### 2. Run Database Migrations & Create First Admin
```powershell
cd sevaai\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.cli create-admin --email admin@example.com --name "SevaAI Admin"
```

### 3. Start Backend & Frontend
```powershell
# Terminal 1 (Backend)
cd sevaai\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 (Frontend)
cd sevaai\frontend
python -m http.server 3000
```
Open `http://localhost:3000` in your browser and `http://localhost:8000/docs` for OpenAPI documentation.

> **Windows Note:** On Windows hosts with Application Control policies blocking unsigned `.venv` PyTorch DLLs (`WinError 4551`), run the backend via Docker (`sevaai/backend/Dockerfile`) or Linux CI.

---

## Testing

```powershell
cd sevaai\backend
.\.venv\Scripts\python.exe -m pytest -v
```
Tests mock Gemini and embedding models so CI runs offline without API charges.

---

## Documentation (Diátaxis)

- **Tutorials & How-To:** [Ingestion & OCR Guide](file:///c:/Users/Dell/Desktop/SevaAI/sevaai/docs/INGESTION_AND_OCR_GUIDE.md) · [Deployment Guide](file:///c:/Users/Dell/Desktop/SevaAI/sevaai/docs/DEPLOYMENT_GUIDE.md) · [Demo & Screenshot Guide](file:///c:/Users/Dell/Desktop/SevaAI/sevaai/docs/DEMO_AND_SCREENSHOT_GUIDE.md)
- **Reference:** [API Specification](file:///c:/Users/Dell/Desktop/SevaAI/sevaai/docs/API_SPEC.md) · [Testing & Troubleshooting](file:///c:/Users/Dell/Desktop/SevaAI/sevaai/docs/TESTING_AND_TROUBLESHOOTING.md)
- **Explanation:** [C4 & System Architecture](file:///c:/Users/Dell/Desktop/SevaAI/sevaai/docs/ARCHITECTURE_AND_C4.md) · [RAG & Citation Strategy](file:///c:/Users/Dell/Desktop/SevaAI/sevaai/docs/RAG_AND_CITATIONS.md)
- **Governance:** [CONTRIBUTING.md](file:///c:/Users/Dell/Desktop/SevaAI/CONTRIBUTING.md) · [SECURITY.md](file:///c:/Users/Dell/Desktop/SevaAI/SECURITY.md) · [CHANGELOG.md](file:///c:/Users/Dell/Desktop/SevaAI/CHANGELOG.md)

## Known Limitations & Licensing

- **Translation:** `TRANSLATION_PROVIDER=local` does not translate text; set `TRANSLATION_PROVIDER=gemini` with a valid `GEMINI_API_KEY` for EN/HI/MR translation.
- **Single-Node Vector Store:** FAISS runs in-process on a single instance (configured with a Render Persistent Disk for single-node MVP durability).
- **License:** No open-source license file has been added yet pending the project owner's licensing decision.
