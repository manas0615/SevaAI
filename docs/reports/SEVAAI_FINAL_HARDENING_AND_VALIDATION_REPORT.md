# SevaAI — Authoritative Hardening & Validation Report

**Date:** 2026-12-16
**Scope:** Public repository hardening, CI repair, Gitleaks audit, chunking accuracy, and PDF rights review.

## 1. CI Root Cause & Repair
- **Root Cause:** `.github/workflows/ci.yml` invoked `pytest -v` directly as an executable entrypoint, which sets `sys.path[0]` to the `pytest` binary directory rather than `sevaai/backend`, causing `ModuleNotFoundError: No module named 'app'` when loading `tests/conftest.py`.
- **Fix:** Updated [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) to use `actions/checkout@v7`, `actions/setup-python@v7`, explicit `PYTHONPATH: ${{ github.workspace }}/sevaai/backend`, `python -m compileall -q app`, `python -m alembic upgrade head`, and `python -m pytest -v`.

## 2. Chunking & Tokenizer Accuracy
- **Selected Approach:** Accurately documented word- and character-bounded chunking (`<= 160` words, `<= 900` chars).
- **Changes:** Renamed misleading token-named parameters in `sevaai/backend/app/utils/chunking.py` (`chunk_size_words`, `chunk_overlap_words`, `max_chars=900`), renamed `test_bounded_word_and_char_chunking`, and updated documentation to state explicitly that model-specific 256-token budget verification (for dense numeric, Hindi, and Marathi text) remains outstanding.

## 3. Verification Summary

| Check | Result | Details |
|---|---|---|
| `python -m compileall -q app` | **PASS** | Clean compilation |
| `python -m alembic upgrade head` (SQLite) | **PASS** | `0001_initial_schema` applied |
| `alembic upgrade head --sql` (PostgreSQL DDL) | **PASS** | Valid Postgres DDL generated |
| `python -m pytest -v` (with `PYTHONPATH=.`) | **PASS (15/15)** | Mocked embeddings/AI + real `tesseract` OCR |
| Playwright Real Frontend ↔ FastAPI E2E | **PASS** | Register, login, `/auth/me`, `/documents`, `admin.html` 403 guard, logout |
| Playwright Responsive Suite (Chromium) | **PASS (70/70)** | 7 pages × 10 viewports, 0 horizontal overflow (emulation only) |
| Gitleaks `v8.24.2` (`--log-opts="--all"` & `HEAD`) | **PASS** | 0 real secrets; 2 test-fixture placeholders allowlisted by exact fingerprint |
| Markdown Links & Deployment Configs | **PASS** | All relative links valid; `Dockerfile`, `.dockerignore`, `render.yaml`, `vercel.json` verified |
| Live PostgreSQL / Docker / Local `torch` | **BLOCKED** | Local Postgres 5432 not listening; Docker daemon stopped; Windows `WinError 4551` on `torch_python.dll` |
| Live Gemini 4 Hydrogen Structured RAG | **PARTIAL** | Basic text generation `200 OK` (2673 ms); structured RAG hit transient `503` and exercised Level 3 extractive fallback; Neon blocked by `429` quota |
| Live Deployment | **NOT TESTED** | No cloud deployment performed in this campaign |
