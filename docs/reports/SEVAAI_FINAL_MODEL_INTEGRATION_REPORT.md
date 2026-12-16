# SevaAI — Final Model Integration Report

**Date:** 2026-12-16  
**Primary Model:** `gemini-4-hydrogen` (`GEMINI_THINKING_LEVEL=medium`)  
**SDK:** `google-genai==2.8.0`

---

## 1. SDK & API Evaluation (`generateContent` vs `Interactions`)
- **SDK Inspection:** `google-genai 2.8.0` provides both `client.models.generate_content` (with `ThinkingConfig(thinking_level="medium")`) and experimental `client.interactions.create(..., store=False)`.
- **Live Verification Findings:**
  - `client.models.list()` succeeded with the updated `GEMINI_API_KEY`, confirming `models/gemini-4-hydrogen` and `models/gemini-4-neon` are present in the project's model catalog (while `gemini-2.5-flash` returned `404 NOT_FOUND` as deprecated for new users).
  - `client.interactions.create(model="gemini-4-hydrogen", store=False, ...)` consistently timed out (>30s) in this environment, whereas `client.models.generate_content(model="gemini-4-hydrogen", ...)` succeeded in **2673 ms** (`58` total tokens, `17` thoughts tokens) when `HttpOptions(timeout>=10000)` was set (note: the API rejects deadlines `< 10s` with `400 INVALID_ARGUMENT`).
  - Therefore, `GeminiService` uses `client.models.generate_content` (which is stateless by default) with `ThinkingConfig(thinking_level=self.thinking_level)` and `HttpOptions(timeout=max(10, timeout_seconds) * 1000)`.

## 2. Live Verification Results
- **Basic Text Smoke Test (`gemini-4-hydrogen`):** **PASS** (`2673 ms`, `'OK'`, 58 tokens).
- **Structured JSON RAG Test (`gemini-4-hydrogen`, `thinking_level="medium"`):** Hit Google's transient `503 UNAVAILABLE` ("currently experiencing high demand") during the test window; `RagPipeline` gracefully executed bounded retries and transitioned to **Level 3 `extractive_fallback`** (`ai_generated=False`, `citations=['doc-live-1-v1-p1-c0']`), and **Level 4 `fallback`** (`ai_unavailable_no_context`) on out-of-scope queries.
- **Hydrogen vs Neon Comparison:** `gemini-4-neon` returned `429 RESOURCE_EXHAUSTED` ("exceeded your current quota") on the configured key, so side-by-side comparison could not be completed on Neon. `gemini-4-hydrogen` remains the default.
- **Key Revocation:** Owner must confirm revocation of the previously exposed key in Google AI Studio.
