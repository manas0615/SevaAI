# Security Policy

## Reporting a Vulnerability
Please do **not** open public GitHub issues for security vulnerabilities. Report security concerns privately to the repository maintainer with steps to reproduce and affected file paths.

## Implemented Security Controls
- **Authentication & RBAC:** `bcrypt` password hashing, HS256 JWTs, and `require_admin` role enforcement for all document ingestion, reprocessing, metadata mutation, and deletion endpoints.
- **Production Secret Guard:** Application refuses to start in `production` if `SECRET_KEY` is missing, `"change-me"`, or shorter than 32 characters.
- **Upload & URL Hardening:** PDF magic-byte (`%PDF-`) verification, MIME and 20 MB size limits, SHA-256 deduplication, and SSRF protection (domain allowlist, private/loopback/link-local IP blocking, redirect validation).
- **Prompt-Injection Defense:** System instructions are separated from `<untrusted_document_context>` delimiters, and cited chunk IDs are strictly validated against retrieved chunks.
- **Rate Limiting & Headers:** Sliding-window rate limits on `/auth/*` and `/api/v1/ask`, strict CORS allowlisting, and security response headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
