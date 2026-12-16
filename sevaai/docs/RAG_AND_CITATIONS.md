# RAG Pipeline, Grounding & Citation Strategy

## 1. End-to-End Flow
`Query → Language Detection → (Optional Gemini Translation) → Embedding → FAISS Search + Metadata Filter + Dedup → Context Assembly → Gemini Structured JSON → Citation Verification → Grounding Check → Response`

## 2. Prompt-Injection Defense
- System rules are passed via `GenerateContentConfig(system_instruction=...)`, completely separate from user input and retrieved chunks.
- Retrieved passages are wrapped in `<untrusted_document_context>...</untrusted_document_context>` and explicitly marked as passive reference data.
- `GeminiService` enforces `response_mime_type="application/json"` with bounded retries (`GEMINI_MAX_RETRIES=2`).

## 3. Citation & Abstention Enforcement
- Every non-fallback answer must cite at least one `chunk_id` that exists in the retrieved `allowed_sources` set; fabricated or empty citations trigger `invalid_or_missing_citations` fallback.
- `should_fallback_for_retrieval` enforces `MIN_CONTEXT_CHUNKS`.
- `should_fallback_for_generation` rejects empty answers and low lexical-grounding ratios.

## 4. Multilingual Behavior
- `TranslationService.detect_language` detects `en`, `hi`, `mr`.
- `TRANSLATION_PROVIDER=local` does **not** translate and keeps `translated_query=false`, `translated_response=false`.
- `TRANSLATION_PROVIDER=gemini` uses Gemini for translation and sets `translated_*=true` only when translation actually occurred.
- Unsupported target languages return an honest `unsupported_language:<code>` fallback.


## 5. AI Provider Reliability & 4-Level Fallback Hierarchy (`app/services/ai_provider.py`, `app/rag/pipeline.py`)
1. **Level 1 — Primary AI Provider (`GeminiService`):** Attempts structured JSON generation via Google Gemini with bounded retries on transient errors (`rate_limited`, `service_unavailable`, `network_error`, `timeout`) and **zero retries** on permanent errors (`auth_error`, `quota_exhausted`, `unsupported_model`).
2. **Level 2 — Optional Secondary AI Provider (`OpenAICompatibleProvider`):** Attempted only when `SECONDARY_AI_BASE_URL`, `SECONDARY_AI_API_KEY`, and `SECONDARY_AI_MODEL` are configured. Marks `provider_status="degraded"` when used.
3. **Level 3 — Extractive Document-Based Fallback:** When AI generation is unavailable and retrieved passages exist, returns `status="extractive_fallback"`, `ai_generated=false`, `fallback=true`, `provider_status="unavailable"`, and surfaces the verified retrieved excerpts with document titles, page numbers, and official source URLs without fabricating eligibility or application steps.
4. **Level 4 — Safe Service-Unavailable Response:** When no relevant passages exist and AI is unavailable, returns `status="fallback"`, `success=false`, `sources=[]`.

## 6. Health & Readiness Semantics (`GET /health` & `GET /health/ready`)
- `GET /health` reports application liveness (`{"status": "ok"}`).
- `GET /health/ready` reports `database`, `vector_store`, and `ai_provider` independently, returning `status="degraded"` (rather than crashing or blocking document browsing) when the AI provider is unconfigured or unavailable.
