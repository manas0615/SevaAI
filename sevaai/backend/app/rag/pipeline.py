import time
from dataclasses import dataclass
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.schemas import AskMeta, AskResponse, SourceChunk, StructuredAnswer
from app.rag.retriever import RetrievedChunk, Retriever
from app.rag.safety import should_fallback_for_generation, should_fallback_for_retrieval
from app.services.ai_provider import BaseAIProvider, FailureCategory, ProviderResult
from app.services.gemini_service import GeminiService
from app.services.translation_service import TranslationService

logger = get_logger(__name__)


@dataclass
class PipelineResult:
    response: AskResponse
    normalized_query: str
    source_language: str
    target_language: str
    max_similarity: float
    min_similarity: float
    retrieval_count: int
    threshold_passed: bool
    fallback_reason: str | None
    latency_ms: int


class RagPipeline:
    def __init__(
        self,
        retriever: Retriever | None = None,
        gemini_service: GeminiService | None = None,
        secondary_provider: BaseAIProvider | None = None,
        translation_service: TranslationService | None = None,
    ) -> None:
        self.retriever = retriever or Retriever()
        self.gemini = gemini_service or GeminiService()
        self.secondary_provider = secondary_provider
        self.translation = translation_service or TranslationService(gemini_service=self.gemini)

    @staticmethod
    def _ensure_list(value: Any) -> list[str] | None:
        if value is None:
            return None
        if isinstance(value, list):
            cleaned = [str(x).strip() for x in value if x is not None and str(x).strip()]
            return cleaned or None
        if isinstance(value, str) and value.strip():
            return [value.strip()]
        return None

    @staticmethod
    def _ensure_string(value: Any) -> str | None:
        if value is None:
            return None
        if isinstance(value, str):
            return value.strip() or None
        if isinstance(value, list):
            joined = " ".join(str(x).strip() for x in value if x is not None and str(x).strip())
            return joined or None
        return None

    @staticmethod
    def _to_source_chunk(item: RetrievedChunk) -> SourceChunk:
        return SourceChunk(
            doc_id=item.doc_id,
            chunk_id=item.chunk_id,
            title=item.title,
            issuing_authority=item.issuing_authority,
            official_source_url=item.official_source_url,
            source_ref=item.source_ref,
            page_number=item.page_number,
            version=item.version,
            score=item.score,
            text=item.text,
        )

    @staticmethod
    def _fallback(
        query_id: str,
        reason: str,
        source_language: str,
        response_language: str,
        max_similarity: float,
        min_similarity: float,
        retrieval_count: int,
        translated_query: bool,
        translated_response: bool,
        latency_ms: int,
        provider_status: str = "healthy",
    ) -> AskResponse:
        settings = get_settings()
        return AskResponse(
            success=False,
            status="fallback",
            ai_generated=False,
            fallback=True,
            provider_status=provider_status,
            query_id=query_id,
            answer=StructuredAnswer(
                overview=None,
                eligibility=None,
                documents=None,
                next_steps=None,
                source=None,
            ),
            fallback_reason=reason,
            sources=[],
            meta=AskMeta(
                source_language=source_language,
                normalized_language=settings.default_language,
                response_language=response_language,
                similarity_threshold=settings.similarity_threshold,
                max_similarity=max_similarity,
                min_similarity=min_similarity,
                retrieval_count=retrieval_count,
                threshold_passed=False,
                translated_query=translated_query,
                translated_response=translated_response,
                latency_ms=latency_ms,
            ),
        )

    def _extractive_fallback(
        self,
        query_id: str,
        reason: str,
        chunks: list[RetrievedChunk],
        source_language: str,
        response_language: str,
        max_similarity: float,
        min_similarity: float,
        retrieval_count: int,
        translated_query: bool,
        latency_ms: int,
        provider_status: str,
    ) -> AskResponse:
        """Level 3 fallback: surface verified retrieved excerpts without AI fabrication."""
        settings = get_settings()
        top_chunks = chunks[: min(3, len(chunks))]
        return AskResponse(
            success=True,
            status="extractive_fallback",
            ai_generated=False,
            fallback=True,
            provider_status=provider_status,
            query_id=query_id,
            answer=StructuredAnswer(
                overview=(
                    "AI generation is temporarily unavailable. Showing verified extractive passages "
                    "retrieved directly from official government documents below."
                ),
                eligibility=None,
                documents=None,
                next_steps=None,
                source=[c.chunk_id for c in top_chunks],
            ),
            fallback_reason=reason,
            sources=[self._to_source_chunk(c) for c in top_chunks],
            meta=AskMeta(
                source_language=source_language,
                normalized_language=settings.default_language,
                response_language=response_language,
                similarity_threshold=settings.similarity_threshold,
                max_similarity=max_similarity,
                min_similarity=min_similarity,
                retrieval_count=retrieval_count,
                threshold_passed=True,
                translated_query=translated_query,
                translated_response=False,
                latency_ms=latency_ms,
            ),
        )

    @staticmethod
    def _payload_to_text(payload: StructuredAnswer) -> str:
        parts: list[str] = []
        if payload.overview:
            parts.append(payload.overview)
        if payload.eligibility:
            parts.append(payload.eligibility)
        if payload.documents:
            parts.append(" ".join(payload.documents))
        if payload.next_steps:
            parts.append(" ".join(payload.next_steps))
        return " ".join(parts).strip()

    def _maybe_translate_payload(self, payload: StructuredAnswer, response_language: str) -> tuple[StructuredAnswer, bool]:
        settings = get_settings()
        if response_language == settings.default_language:
            return payload, False

        any_translated = False

        def tr(val: str | None) -> str | None:
            nonlocal any_translated
            if not val:
                return None
            out, did = self.translation.translate(val, settings.default_language, response_language)
            if did:
                any_translated = True
            return out

        overview = tr(payload.overview)
        eligibility = tr(payload.eligibility)
        documents = [tr(item) or item for item in payload.documents] if payload.documents else None
        next_steps = [tr(item) or item for item in payload.next_steps] if payload.next_steps else None

        return (
            StructuredAnswer(
                overview=overview,
                eligibility=eligibility,
                documents=documents,
                next_steps=next_steps,
                source=payload.source,
            ),
            any_translated,
        )

    def _generate_with_hierarchy(
        self,
        query: str,
        context_text: str,
        allowed_sources: list[str],
    ) -> tuple[ProviderResult, str]:
        # Level 1: Primary provider (Gemini)
        if hasattr(self.gemini, "generate_structured"):
            primary_res = self.gemini.generate_structured(
                query=query,
                context=context_text,
                allowed_sources=allowed_sources,
            )
        else:
            # Backwards-compatible shim for simple test doubles
            raw = self.gemini.generate_structured_answer(
                query=query,
                context=context_text,
                allowed_sources=allowed_sources,
            )
            primary_res = ProviderResult(ok=True, data=raw, provider_name="gemini")

        if primary_res.ok:
            return primary_res, "healthy"

        # Level 2: Optional secondary provider
        if self.secondary_provider is not None and self.secondary_provider.is_configured():
            secondary_res = self.secondary_provider.generate_structured(
                query=query,
                context=context_text,
                allowed_sources=allowed_sources,
            )
            if secondary_res.ok:
                return secondary_res, "degraded"
            return secondary_res, "unavailable"

        return primary_res, "unavailable"

    def ask(
        self,
        query_id: str,
        query: str,
        target_language: str | None = None,
        top_k: int | None = None,
        category: str | None = None,
        language_filter: str | None = None,
        doc_id: str | None = None,
    ) -> PipelineResult:
        settings = get_settings()
        started = time.perf_counter()

        source_language = self.translation.detect_language(query)
        requested_lang = (target_language or "").strip().lower() or None
        if requested_lang and requested_lang not in settings.supported_languages:
            latency_ms = int((time.perf_counter() - started) * 1000)
            reason = f"unsupported_language:{requested_lang}"
            response = self._fallback(
                query_id=query_id,
                reason=reason,
                source_language=source_language,
                response_language=settings.default_language,
                max_similarity=0.0,
                min_similarity=0.0,
                retrieval_count=0,
                translated_query=False,
                translated_response=False,
                latency_ms=latency_ms,
            )
            return PipelineResult(
                response, query, source_language, settings.default_language, 0.0, 0.0, 0, False, reason, latency_ms
            )

        desired_language = requested_lang or source_language or settings.default_language
        if desired_language not in settings.supported_languages:
            desired_language = settings.default_language

        if source_language != settings.default_language:
            normalized_query, translated_query = self.translation.translate(
                query, source_language, settings.default_language
            )
        else:
            normalized_query, translated_query = query, False

        chunks = self.retriever.retrieve(
            normalized_query,
            top_k=top_k,
            category=category,
            language_filter=language_filter,
            doc_id=doc_id,
        )

        retrieval_count = len(chunks)
        max_similarity = max((c.score for c in chunks), default=0.0)
        min_similarity = min((c.score for c in chunks), default=0.0)

        fallback_retrieval, reason = should_fallback_for_retrieval(retrieval_count)
        if fallback_retrieval:
            latency_ms = int((time.perf_counter() - started) * 1000)
            provider_health = self.gemini.health_status() if hasattr(self.gemini, "health_status") else "healthy"
            final_reason = (
                "ai_unavailable_no_context"
                if provider_health in {"unavailable", "unconfigured"}
                else (reason or "insufficient_context")
            )
            response = self._fallback(
                query_id=query_id,
                reason=final_reason,
                source_language=source_language,
                response_language=desired_language,
                max_similarity=max_similarity,
                min_similarity=min_similarity,
                retrieval_count=retrieval_count,
                translated_query=translated_query,
                translated_response=False,
                latency_ms=latency_ms,
                provider_status="unavailable" if provider_health == "unavailable" else "healthy",
            )
            return PipelineResult(
                response,
                normalized_query,
                source_language,
                desired_language,
                max_similarity,
                min_similarity,
                retrieval_count,
                False,
                response.fallback_reason,
                latency_ms,
            )

        context_text = "\n\n".join(
            f"[chunk_id={c.chunk_id} doc_id={c.doc_id} title={c.title or c.doc_id} page={c.page_number} score={c.score:.4f}]\n{c.text}"
            for c in chunks
        )[: settings.max_context_chars]

        gen_result, provider_status = self._generate_with_hierarchy(
            query=normalized_query,
            context_text=context_text,
            allowed_sources=[c.chunk_id for c in chunks],
        )

        # Level 3: AI provider failed -> Extractive document-based fallback (preserving citations)
        if not gen_result.ok:
            latency_ms = int((time.perf_counter() - started) * 1000)
            category_str = (
                gen_result.error_category.value
                if isinstance(gen_result.error_category, FailureCategory)
                else "provider_unavailable"
            )
            extractive_reason = f"ai_unavailable:{category_str}"
            response = self._extractive_fallback(
                query_id=query_id,
                reason=extractive_reason,
                chunks=chunks,
                source_language=source_language,
                response_language=desired_language,
                max_similarity=max_similarity,
                min_similarity=min_similarity,
                retrieval_count=retrieval_count,
                translated_query=translated_query,
                latency_ms=latency_ms,
                provider_status=provider_status,
            )
            return PipelineResult(
                response,
                normalized_query,
                source_language,
                desired_language,
                max_similarity,
                min_similarity,
                retrieval_count,
                True,
                extractive_reason,
                latency_ms,
            )

        parsed = gen_result.data
        fallback_flag = bool(parsed.get("fallback", False))
        reason = parsed.get("reason")

        structured = StructuredAnswer(
            overview=self._ensure_string(parsed.get("overview")),
            eligibility=self._ensure_string(parsed.get("eligibility")),
            documents=self._ensure_list(parsed.get("documents")),
            next_steps=self._ensure_list(parsed.get("next_steps")),
            source=self._ensure_list(parsed.get("source")),
        )

        raw_citations = structured.source or []
        citations = [str(x) for x in raw_citations if str(x)]
        allowed_ids = {c.chunk_id for c in chunks}

        if not fallback_flag and (not citations or not set(citations).issubset(allowed_ids)):
            fallback_flag = True
            reason = "invalid_or_missing_citations"

        if not fallback_flag:
            contexts = [c.text for c in chunks]
            fallback_generation, generation_reason = should_fallback_for_generation(
                self._payload_to_text(structured),
                contexts,
            )
            if fallback_generation:
                fallback_flag = True
                reason = generation_reason or "low_grounding_ratio"

        if fallback_flag:
            latency_ms = int((time.perf_counter() - started) * 1000)
            response = self._fallback(
                query_id=query_id,
                reason=reason or "model_marked_fallback",
                source_language=source_language,
                response_language=desired_language,
                max_similarity=max_similarity,
                min_similarity=min_similarity,
                retrieval_count=retrieval_count,
                translated_query=translated_query,
                translated_response=False,
                latency_ms=latency_ms,
                provider_status=provider_status,
            )
            return PipelineResult(
                response,
                normalized_query,
                source_language,
                desired_language,
                max_similarity,
                min_similarity,
                retrieval_count,
                False,
                response.fallback_reason,
                latency_ms,
            )

        structured, translated_response = self._maybe_translate_payload(structured, desired_language)
        latency_ms = int((time.perf_counter() - started) * 1000)

        source_map = {c.chunk_id: c for c in chunks}
        cited_chunks = [source_map[c] for c in citations if c in source_map]

        response = AskResponse(
            success=True,
            status="ok",
            ai_generated=True,
            fallback=False,
            provider_status=provider_status,
            query_id=query_id,
            answer=structured,
            fallback_reason=None,
            sources=[self._to_source_chunk(item) for item in cited_chunks],
            meta=AskMeta(
                source_language=source_language,
                normalized_language=settings.default_language,
                response_language=desired_language,
                similarity_threshold=settings.similarity_threshold,
                max_similarity=max_similarity,
                min_similarity=min_similarity,
                retrieval_count=retrieval_count,
                threshold_passed=True,
                translated_query=translated_query,
                translated_response=translated_response,
                latency_ms=latency_ms,
            ),
        )

        return PipelineResult(
            response,
            normalized_query,
            source_language,
            desired_language,
            max_similarity,
            min_similarity,
            retrieval_count,
            True,
            None,
            latency_ms,
        )
