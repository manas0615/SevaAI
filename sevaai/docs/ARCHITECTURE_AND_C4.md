# SevaAI — Architecture & C4 Diagrams

Editable Mermaid sources for all diagrams are stored in [docs/architecture/diagrams/](../../docs/architecture/diagrams/).

## 1. System Context Diagram
```mermaid
flowchart TB
    Citizen["Citizen User (Web Browser)"]
    Admin["Administrator (Web Browser)"]
    SevaAI["SevaAI Platform (Document-Grounded GovTech RAG)"]
    GovSources["Official Government Portals (.gov.in / .nic.in)"]
    Gemini["Google Gemini 4 Hydrogen (Primary AI)"]
    Secondary["Optional Secondary AI (OpenAI-Compatible)"]

    Citizen -->|"Asks scheme questions & views citations"| SevaAI
    Admin -->|"Uploads PDFs, imports URLs & manages lifecycle"| SevaAI
    Admin -->|"Provides official PDFs"| GovSources
    SevaAI -->|"SSRF-validated PDF download"| GovSources
    SevaAI -->|"Stateless JSON generation"| Gemini
    SevaAI -.->|"Level 2 fallback (when configured)"| Secondary
```

## 2. Container Diagram
```mermaid
flowchart TB
    Browser["Browser Frontend (HTML, CSS, JS)"]
    API["FastAPI Backend (/api/v1/*, /health, /health/ready)"]
    Auth["Auth & RBAC (bcrypt, HS256 JWT, Rate Limiter)"]
    Ingest["Ingestion & OCR (PyMuPDF, Tesseract OCR, SHA-256)"]
    Embed["Embeddings (SentenceTransformers all-MiniLM-L6-v2)"]
    FAISS["FAISS Vector Store (IndexFlatIP + metadata.json)"]
    SQL["Relational DB (SQLite verified / PostgreSQL target)"]
    PDFStore["PDF Storage (Local disk / Render Persistent Disk)"]
    Gemini["GeminiService (gemini-4-hydrogen)"]
    Secondary["OpenAICompatibleProvider (Optional)"]

    Browser -->|"HTTPS REST JSON + Bearer JWT"| API
    API --> Auth
    API --> Ingest
    API --> Embed
    Ingest --> PDFStore
    Ingest --> SQL
    Ingest --> Embed
    Embed --> FAISS
    API --> FAISS
    API --> SQL
    API --> Gemini
    API -.-> Secondary
```

## 3. Document Ingestion Flow
See [03-document-ingestion-flow.mmd](../../docs/architecture/diagrams/03-document-ingestion-flow.mmd).

## 4. RAG Question-Answering & 4-Level Fallback Flow
See [04-rag-qa-flow.mmd](../../docs/architecture/diagrams/04-rag-qa-flow.mmd).

## 5. Reference Deployment Architecture
> **Status:** Reference deployment architecture — configured (`render.yaml`, `vercel.json`, `Dockerfile`) but **not yet deployed or runtime-verified**.

See [05-reference-deployment.mmd](../../docs/architecture/diagrams/05-reference-deployment.mmd).

## 6. Database Schema & Crash Recovery
- `users`: `id`, `email` (unique lowercase), `full_name`, `password_hash`, `role` (`user`|`admin`), `is_active`, `created_at`
- `documents`: `id`, `title`, `issuing_authority`, `department`, `scheme_name`, `jurisdiction`, `category`, `language`, `official_source_url`, `document_identifier`, `sha256_checksum` (unique), `version`, `publication_date`, `effective_date`, `last_updated_date`, `ingestion_timestamp`, `processing_status`, `storage_ref`, `original_filename`, `file_size_bytes`, `chunk_count`, `page_count`, `extraction_warnings`, `created_at`, `updated_at`
- `ingestion_jobs`: `id`, `document_id` (FK -> `documents.id` CASCADE), `status`, `started_at`, `completed_at`, `failure_reason`, `stats`
- `query_logs`: `id`, `user_id` (FK -> `users.id` SET NULL), `query_length`, `source_language`, `target_language`, `response_language`, `model_name`, `retrieval_count`, `min_similarity`, `max_similarity`, `threshold_passed`, `fallback_reason`, `latency_ms`, `created_at`
- **Crash Recovery:** `lifespan` calls `recover_interrupted_jobs()` on startup to transition stale `pending`/`processing` records to `failed` so administrators can reprocess them cleanly.
