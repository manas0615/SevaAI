# SevaAI — Final Test Report *(Historical Snapshot)*

> **Note:** This report captures the test snapshot from the prior implementation phase (13/13 tests). For the current authoritative test counts (15/15 backend tests, 70/70 Playwright viewport checks, real E2E, and Gitleaks scans), see [SEVAAI_FINAL_HARDENING_AND_VALIDATION_REPORT.md](SEVAAI_FINAL_HARDENING_AND_VALIDATION_REPORT.md).

**Date:** 2026-12-16  
**Test Environment:** `sevaai/backend/.venv` (Python 3.11.9, pytest 8.3.5, Tesseract v5.4.0.20240606).

---

## 1. Executed Verification Commands & Outcomes

| Check | Command | Outcome | Details |
|---|---|---|---|
| **Alembic Migration** | `.\.venv\Scripts\python.exe -m alembic upgrade head` | **PASS** | Ran `0001_initial_schema` cleanly on SQLite. |
| **Pytest Suite** | `.\.venv\Scripts\python.exe -m pytest -v` | **PASS (13/13)** | All 13 backend tests (including 3 AI fallback/failure classification tests) passed in 12.93s. |
| **Playwright Browser Suite** | `node .../run_tests.mjs` (Chromium) | **PASS (70/70)** | Zero horizontal overflow across 7 pages × 10 viewports; auth card, password toggle, inline validation, mobile nav, grounded answer, extractive fallback, document library, and admin console verified; 9 screenshots captured. |
| **Live Uvicorn HTTP** | `uvicorn app.main:app --host 127.0.0.1 --port 8019` + `Invoke-RestMethod` | **PASS** | `/health` returned `200 OK` (`{"status":"ok"}`); `/openapi.json` returned `200 OK` with all 13 routes. |

## 2. Pytest Breakdown (10 Passed, 0 Failed)
1. `tests/test_auth.py::test_health_and_readiness` — **PASS**
2. `tests/test_auth.py::test_register_case_insensitive_duplicate_and_login` — **PASS**
3. `tests/test_documents.py::test_non_admin_forbidden_on_document_mutations` — **PASS**
4. `tests/test_documents.py::test_upload_dedup_metadata_reprocess_and_delete` — **PASS**
5. `tests/test_documents.py::test_invalid_pdf_and_ssrf_url_blocked` — **PASS**
6. `tests/test_documents.py::test_scanned_pdf_ocr_fallback` — **PASS** (real `tesseract` OCR on scanned image PDF)
7. `tests/test_rag_pipeline.py::test_token_aware_chunking_bounds` — **PASS**
8. `tests/test_rag_pipeline.py::test_rag_ask_grounded_and_abstention_and_prompt_injection` — **PASS**
9. `tests/test_security_and_config.py::test_production_rejects_weak_secret_key` — **PASS**
10. `tests/test_security_and_config.py::test_security_headers_and_cors` — **PASS**

## 3. Unverified / Environment-Scoped Items
- **Live `SentenceTransformer` (`torch`) & Live Gemini API:** Not executed in local tests because (a) Windows Application Control blocks `torch_python.dll` (`WinError 4551`) on this host, and (b) automated CI mocks `EmbeddingService` and `GeminiService` to avoid network/API charges. Live end-to-end execution with real embeddings + Gemini should be verified on Linux/Docker/Render after rotating the Gemini API key.
- **Automated Browser E2E (Playwright/Cypress):** Not run; frontend workflows were verified by code inspection against the OpenAPI contract.
