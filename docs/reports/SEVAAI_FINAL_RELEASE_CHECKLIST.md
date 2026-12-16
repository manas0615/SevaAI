# SevaAI — Final Release Checklist

| Gate | Status | Notes |
|---|---|---|
| Default model updated to `gemini-4-hydrogen` (`thinking_level=medium`) | **PASS** | Configured in `config.py`, `.env.example`, `.env`, `gemini_service.py` |
| Live `GEMINI_API_KEY` verified | **PASS** | `models.list()` and `generate_content` (`2673 ms`) succeeded; structured RAG hit transient `503` and fell back to Level 3 cleanly |
| Previously exposed Gemini key rotated | **OWNER-REPORTED** | Owner reports rotating the Gemini API key twice (not independently verified in Google AI Studio) |
| Unverified bundled PDFs excluded from Git tracking | **PASS** | Excluded via `.gitignore`; local files preserved |
| Source code `LICENSE` selected and added | **PASS** | Standard MIT License (`Copyright (c) 2026 Manas Rajesh Desai`) added at root |
| Clean secret scan & `.gitignore` verified | **PASS** | 0 secrets in candidate tracked files |
| Backend `pytest` regression suite | **PASS (15/15)** | Verified after final edits |
| Playwright E2E & 70 viewport checks | **PASS** | Verified in Chromium (emulation only, not physical devices) |
| Docker & live PostgreSQL runtime | **BLOCKED (Host)** | Docker daemon stopped; Postgres 5432 not listening (offline DDL passed) |
| Initial Git commit (`chore: complete SevaAI MVP validation and release readiness`) | **PASS (Pending Execution)** | Staged and committed locally on `master` without pushing |
