# Live Gemini 4 Hydrogen Manual Verification Procedure

Use this owner-executed procedure to verify live `gemini-4-hydrogen` integration against a running Linux/Docker backend with your real `GEMINI_API_KEY` (never commit or log the key).

## Prerequisites
- Backend running (e.g. Docker container on `http://127.0.0.1:8000`) with:
  - `GEMINI_API_KEY=<your-live-key>`
  - `GEMINI_MODEL=gemini-4-hydrogen`
  - `GEMINI_THINKING_LEVEL=medium`
- An admin account created (`python -m app.cli create-admin --email admin@example.com`).

## Verification Steps
1. **Readiness Check:** `GET /health/ready` → confirm `status == "ready"` and `ai_provider.primary == "healthy"`.
2. **Upload Permitted Test PDF:** Sign in as admin (`POST /api/v1/auth/token`), upload a synthetic or permitted PDF via `POST /api/v1/documents/upload`, and confirm `processing_status == "indexed"` via `GET /api/v1/documents/{id}`.
3. **Grounded RAG & Citations (`gemini-4-hydrogen`):** Call `POST /api/v1/ask` with a question covered by the uploaded PDF. Confirm:
   - `status == "ok"`, `ai_generated == true`, `fallback == false`, `provider_status == "healthy"`
   - `sources` references the actual uploaded `doc_id` and `page_number`.
4. **Insufficient Evidence Abstention:** Call `POST /api/v1/ask` with an out-of-scope question (e.g., weather forecast). Confirm `success == false`, `status == "fallback"`, `fallback_reason == "insufficient_context"`, and `sources == []`.
5. **Extractive Fallback Check:** Temporarily start an isolated container with an invalid `GEMINI_API_KEY`, ask the covered question, and confirm `status == "extractive_fallback"`, `ai_generated == false`, `fallback == true`, and preserved `sources`.
