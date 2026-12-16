# SevaAI — Architecture & C4 Diagrams

## 1. C4 System Context
```mermaid
flowchart TB
    Citizen["Citizen User"] -->|"Asks questions & views citations"| SevaAI["SevaAI GovTech RAG Platform"]
    Admin["Government / Platform Admin"] -->|"Uploads & manages official PDFs"| SevaAI
    SevaAI -->|"Generates grounded JSON answers"| Gemini["Google Gemini API"]
    SevaAI -->|"Imports PDFs from allowlisted .gov.in / .nic.in"| GovPortals["Official Government Portals"]
```

## 2. C4 Backend Component Architecture
```mermaid
flowchart TB
    API["FastAPI Routers (/api/v1/auth, /ask, /documents, /health)"] --> Security["Security, RBAC & Rate Limiter"]
    API --> Ingestion["Ingestion Service (PyMuPDF + Tesseract OCR + Chunking)"]
    API --> RAG["RAG Pipeline (Retriever + Safety + GeminiService)"]
    Ingestion --> DB["SQLAlchemy + Alembic (SQLite / PostgreSQL)"]
    Ingestion --> FAISS["Shared FaissVectorStore (IndexFlatIP + metadata.json)"]
    RAG --> FAISS
    RAG --> DB
```

## 3. Database Schema
- `users`: `id`, `email` (unique, lowercase), `full_name`, `password_hash`, `role` (`user`|`admin`), `is_active`, `created_at`
- `documents`: `id`, `title`, `issuing_authority`, `department`, `scheme_name`, `jurisdiction`, `category`, `language`, `official_source_url`, `document_identifier`, `sha256_checksum` (unique), `version`, `publication_date`, `effective_date`, `last_updated_date`, `ingestion_timestamp`, `processing_status`, `storage_ref`, `original_filename`, `file_size_bytes`, `chunk_count`, `page_count`, `extraction_warnings`, `created_at`, `updated_at`
- `ingestion_jobs`: `id`, `document_id` (FK -> `documents.id`), `status`, `started_at`, `completed_at`, `failure_reason`, `stats`
- `query_logs`: `id`, `user_id` (FK -> `users.id`), `query_length`, `source_language`, `target_language`, `response_language`, `model_name`, `retrieval_count`, `min_similarity`, `max_similarity`, `threshold_passed`, `fallback_reason`, `latency_ms`, `created_at`

## 4. Key Design Decisions
- **FAISS on Persistent Disk vs OpenSearch:** Chosen for single-node MVP simplicity and zero external vector-DB cost. Requires single-instance scaling on Render with a Persistent Disk (`/var/data/sevaai`).
- **Vanilla HTML/CSS/JS Frontend:** Preserved existing zero-build static frontend for fast Vercel deployment and low maintenance overhead.
- **Lazy-Loaded Embeddings:** `EmbeddingService` loads `SentenceTransformer` on first use so `/health` and offline unit tests remain lightweight.
