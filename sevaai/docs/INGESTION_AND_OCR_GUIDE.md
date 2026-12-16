# Government Document Ingestion & OCR Guide

## 1. Upload & URL Validation
- **File Upload (`POST /api/v1/documents/upload`):** Enforces 20 MB limit, PDF MIME type, `%PDF-` magic-byte header, sanitized filename, and SHA-256 checksum deduplication (`409 Conflict` on duplicate).
- **URL Import (`POST /api/v1/documents/ingest-url`):** Enforces `ALLOWED_INGEST_DOMAINS` (`.gov.in,.nic.in`), blocks private/loopback/link-local/reserved IPs via DNS resolution, and re-validates redirects.

## 2. PDF Extraction & OCR Pipeline (`app/utils/chunking.py`)
1. Opens PDF via PyMuPDF (`fitz`). Corrupted or 0-page PDFs fail cleanly with descriptive job `failure_reason`.
2. Extracts page text and structured tables (`page.find_tables()`).
3. **OCR Fallback:** If a page yields `< 40` normalized characters and `OCR_ENABLED=true`, renders the page at 200 DPI and runs `pytesseract` with `OCR_LANGUAGES` (`eng+hin+mar`, falling back to `eng` if a language pack is missing, with a recorded warning).
4. Strips repeated headers/footers across multi-page documents.
5. **Bounded Chunking:** Splits text into `<= 160`-word chunks with `35`-word overlap and a `900`-character ceiling. *(Note: This uses word/character bounds rather than the embedding model's wordpiece tokenizer; model-specific 256-token budget verification for dense/non-ASCII text remains outstanding.)*

## 3. Storage Consistency & Recovery
- Vectors are keyed by `doc_id` and `version`. Reprocessing or deleting a document calls `FaissVectorStore.delete_by_doc_id(doc_id)` before adding new vectors.
- If a background job fails, `documents.processing_status` and `ingestion_jobs.status` are marked `failed` with `failure_reason`, and an admin can retry via `POST /api/v1/documents/{id}/reprocess`.


## 4. Sample Document Setup (Clean Install)
Because unverified third-party/government PDFs are excluded from the public repository, a fresh clone starts with an empty `data/pdfs/` and `vector_store/faiss_index/` directory:
1. Run `alembic upgrade head` and create an admin user (`python -m app.cli create-admin --email admin@example.com`).
2. Start the backend and open `admin.html` (or call `POST /api/v1/documents/upload` / `POST /api/v1/documents/ingest-url`).
3. Upload official PDFs for which you hold redistribution/usage rights, or import directly from allowlisted `.gov.in` / `.nic.in` URLs.
