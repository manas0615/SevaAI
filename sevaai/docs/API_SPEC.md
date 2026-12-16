# SevaAI — API Reference (`/api/v1`)

Interactive OpenAPI docs are served at `/docs` and `/openapi.json`.

## Health
- `GET /health` → `{"status": "ok"}`
- `GET /health/ready` → checks database connectivity (`SELECT 1`).

## Authentication (`/api/v1/auth`)
- `POST /api/v1/auth/register` — Register citizen account (`email`, `password` ≥8 chars, optional `full_name`). Case-insensitive duplicate check returns `409`.
- `POST /api/v1/auth/token` — OAuth2 password form (`username`=email, `password`) → returns `{"access_token", "token_type": "bearer"}`.
- `POST /api/v1/auth/logout` — Authenticated logout acknowledgement.
- `GET /api/v1/auth/me` — Returns current `UserOut` (`id`, `email`, `full_name`, `role`, `is_active`, `created_at`).

## Documents (`/api/v1/documents`)
- `POST /api/v1/documents/upload` *(Admin)* — Multipart PDF upload + metadata fields (`202 Accepted`).
- `POST /api/v1/documents/ingest-url` *(Admin)* — Import PDF from allowlisted `.gov.in` / `.nic.in` URL with SSRF protection (`202 Accepted`).
- `GET /api/v1/documents` — List/search documents (`q`, `category`, `status`). Non-admins see `indexed` documents only.
- `GET /api/v1/documents/{document_id}` — Document provenance details + `jobs`.
- `GET /api/v1/documents/{document_id}/status` — Latest `IngestionJobOut`.
- `PATCH /api/v1/documents/{document_id}` *(Admin)* — Update metadata and sync vector store.
- `POST /api/v1/documents/{document_id}/reprocess` *(Admin)* — Increment `version` and re-index.
- `DELETE /api/v1/documents/{document_id}` *(Admin)* — Delete DB record, PDF file, and FAISS vectors.

## AI Question Answering (`/api/v1/ask`)
- `POST /api/v1/ask` — Authenticated, rate-limited. Request: `{"query": "...", "target_language": "en|hi|mr", "top_k": 8, "category": "...", "doc_id": "..."}`. Returns `AskResponse` with `answer` (`overview`, `eligibility`, `documents`, `next_steps`, `source`), `sources` (document title, authority, page number, score, excerpt, official URL), and `meta`.
