# SevaAI — Final Security Report

**Date:** 2026-12-16

## 1. Remediated Findings
1. **Exposed API Keys (`run_backend.txt`):** Deleted `run_backend.txt`; `.gitignore` excludes `.env`, `.env.*` (except `.env.example`), `.venv/`, `venv/`, `*.db`. **Owner action still required:** manually revoke/rotate the previously exposed Gemini API keys.
2. **Missing Admin RBAC:** Added `User.role` and `require_admin` dependency to all `/documents/upload`, `/ingest-url`, `PATCH`, `/reprocess`, and `DELETE` endpoints.
3. **Weak Production `SECRET_KEY`:** `Settings.validate_production_secrets` blocks startup in `production` if `SECRET_KEY` is missing, `"change-me"`, or `< 32` characters.
4. **Wildcard CORS:** Replaced `allow_origins=["*"]` in `main.py` with `settings.allowed_origins`.
5. **Upload & SSRF Risks:** Added 20 MB size limit, MIME + `%PDF-` magic-byte validation, filename sanitization, SHA-256 deduplication, and SSRF validation (domain allowlist, private/loopback/link-local IP blocking, redirect checks).
6. **Prompt Injection:** Separated `system_instruction` from `<untrusted_document_context>` delimiters and enforced chunk-ID citation validation.
7. **Rate Limiting & Security Headers:** Added sliding-window rate limits on `/auth/*` and `/api/v1/ask`, plus `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and `Permissions-Policy`.
8. **Error Leakage & Query Privacy:** Centralized exception handlers omit raw `{exc}` details; `QueryLog` stores operational metrics (`query_length`, similarity, latency) rather than raw query text.

## 2. Remaining Risks / Owner Actions
- **Key Rotation:** Project owner must revoke/rotate the previously exposed Gemini API key.
- **In-Memory Rate Limiter:** Resets on container restart; suitable for single-node MVP.
- **Bundled Sample PDFs:** Verify licensing/public-domain status of `sevaai/backend/data/pdfs/*.pdf` before pushing to a public repository.
