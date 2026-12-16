from types import SimpleNamespace

import httpx

from app.rag.pipeline import RagPipeline
from app.rag.retriever import Retriever
from app.services.ai_provider import BaseAIProvider, FailureCategory, OpenAICompatibleProvider, ProviderResult
from app.services.gemini_service import GeminiService
from app.services.translation_service import TranslationService
from tests.conftest import make_digital_pdf
from tests.test_auth import get_token


class DummySecondaryProvider(BaseAIProvider):
    name = "secondary"

    def __init__(self, configured: bool = True, succeed: bool = True) -> None:
        self._configured = configured
        self._succeed = succeed
        self.calls = 0

    def is_configured(self) -> bool:
        return self._configured

    def health_status(self) -> str:
        return "healthy" if self._configured and self._succeed else ("unconfigured" if not self._configured else "unavailable")

    def generate_structured(self, query: str, context: str, allowed_sources: list[str]) -> ProviderResult:
        self.calls += 1
        if not self._succeed:
            return ProviderResult(
                ok=False,
                data={},
                error_category=FailureCategory.SERVICE_UNAVAILABLE,
                provider_name=self.name,
            )
        first_id = allowed_sources[0] if allowed_sources else "unknown"
        return ProviderResult(
            ok=True,
            data={
                "overview": "Post-Matric Scholarship provides financial assistance to eligible students.",
                "eligibility": "Family income below INR 250000.",
                "documents": ["Aadhaar Card"],
                "next_steps": ["Apply on portal"],
                "source": [first_id],
                "fallback": False,
                "reason": None,
            },
            provider_name=self.name,
        )


def _make_gemini_with_mock(monkeypatch, side_effect_fn):
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key-for-unit-test")
    monkeypatch.setenv("GEMINI_MAX_RETRIES", "2")
    from app.core.config import get_settings

    get_settings.cache_clear()
    svc = GeminiService()
    calls = {"n": 0}

    class FakeModels:
        def generate_content(self, **kwargs):
            calls["n"] += 1
            return side_effect_fn(calls["n"])

    svc.client = SimpleNamespace(models=FakeModels())
    svc.enabled = True
    return svc, calls


def test_gemini_failure_classification_and_retry_policy(monkeypatch):
    # 1. Invalid API key -> no retries
    svc, calls = _make_gemini_with_mock(monkeypatch, lambda _: (_ for _ in ()).throw(Exception("401 API key not valid")))
    res = svc.generate_structured("q", "ctx", ["c1"])
    assert not res.ok
    assert res.error_category == FailureCategory.AUTH_ERROR
    assert calls["n"] == 1

    # 2. Quota exhaustion -> no retries
    svc, calls = _make_gemini_with_mock(monkeypatch, lambda _: (_ for _ in ()).throw(Exception("RESOURCE_EXHAUSTED: quota exceeded")))
    res = svc.generate_structured("q", "ctx", ["c1"])
    assert not res.ok
    assert res.error_category == FailureCategory.QUOTA_EXHAUSTED
    assert calls["n"] == 1

    # 3. Unsupported model -> no retries
    svc, calls = _make_gemini_with_mock(monkeypatch, lambda _: (_ for _ in ()).throw(Exception("404 model not found")))
    res = svc.generate_structured("q", "ctx", ["c1"])
    assert not res.ok
    assert res.error_category == FailureCategory.UNSUPPORTED_MODEL
    assert calls["n"] == 1

    # 4. Rate limit -> bounded retries (1 + 2 = 3 calls)
    monkeypatch.setattr("app.services.gemini_service.time.sleep", lambda _: None)
    svc, calls = _make_gemini_with_mock(monkeypatch, lambda _: (_ for _ in ()).throw(Exception("429 Too Many Requests rate limit")))
    res = svc.generate_structured("q", "ctx", ["c1"])
    assert not res.ok
    assert res.error_category == FailureCategory.RATE_LIMITED
    assert calls["n"] == 3

    # 5. Network timeout -> bounded retries
    svc, calls = _make_gemini_with_mock(monkeypatch, lambda _: (_ for _ in ()).throw(httpx.ReadTimeout("timed out")))
    res = svc.generate_structured("q", "ctx", ["c1"])
    assert not res.ok
    assert res.error_category == FailureCategory.TIMEOUT
    assert calls["n"] == 3

    # 6. Provider outage -> bounded retries
    svc, calls = _make_gemini_with_mock(monkeypatch, lambda _: (_ for _ in ()).throw(Exception("503 Service Unavailable")))
    res = svc.generate_structured("q", "ctx", ["c1"])
    assert not res.ok
    assert res.error_category == FailureCategory.SERVICE_UNAVAILABLE
    assert calls["n"] == 3

    # 7. Malformed JSON response
    svc, calls = _make_gemini_with_mock(monkeypatch, lambda _: SimpleNamespace(text="not-json-at-all"))
    res = svc.generate_structured("q", "ctx", ["c1"])
    assert not res.ok
    assert res.error_category == FailureCategory.MALFORMED_RESPONSE
    assert calls["n"] == 1


def test_secondary_provider_and_extractive_and_empty_fallbacks(test_env, monkeypatch):
    client = test_env["client"]
    admin_token = get_token(client, "admin@sevaai.gov.in", "AdminPass123!")
    pdf_bytes = make_digital_pdf(
        "Post-Matric Scholarship provides financial assistance to students with family income below INR 250000."
    )
    up = client.post(
        "/api/v1/documents/upload",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("scholarship.pdf", pdf_bytes, "application/pdf")},
        data={
            "title": "Post-Matric Scholarship 2026",
            "issuing_authority": "Ministry of Social Justice",
            "official_source_url": "https://scholarships.gov.in/guidelines.pdf",
        },
    )
    assert up.status_code == 202
    doc_id = up.json()["id"]

    retriever = Retriever(embedding_service=test_env["embedder"], vector_store=test_env["vector_store"])

    # Failing primary Gemini
    failing_gemini, _ = _make_gemini_with_mock(monkeypatch, lambda _: (_ for _ in ()).throw(Exception("401 API key invalid")))

    # Level 2: Secondary provider succeeds
    sec_ok = DummySecondaryProvider(configured=True, succeed=True)
    pipe_sec = RagPipeline(
        retriever=retriever,
        gemini_service=failing_gemini,
        secondary_provider=sec_ok,
        translation_service=TranslationService(gemini_service=failing_gemini),
    )
    res_sec = pipe_sec.ask("q1", "Who is eligible for post matric scholarship?")
    assert res_sec.response.success is True
    assert res_sec.response.ai_generated is True
    assert res_sec.response.fallback is False
    assert res_sec.response.provider_status == "degraded"
    assert sec_ok.calls == 1

    # Level 3: Secondary also fails -> Extractive document-based fallback
    sec_fail = DummySecondaryProvider(configured=True, succeed=False)
    pipe_ext = RagPipeline(
        retriever=retriever,
        gemini_service=failing_gemini,
        secondary_provider=sec_fail,
        translation_service=TranslationService(gemini_service=failing_gemini),
    )
    res_ext = pipe_ext.ask("q2", "Who is eligible for post matric scholarship?")
    body = res_ext.response
    assert body.success is True
    assert body.status == "extractive_fallback"
    assert body.ai_generated is False
    assert body.fallback is True
    assert body.provider_status == "unavailable"
    assert body.fallback_reason == "ai_unavailable:service_unavailable"
    # No fabricated eligibility/documents/steps in extractive mode
    assert body.answer.eligibility is None
    assert body.answer.documents is None
    assert body.answer.next_steps is None
    assert len(body.sources) >= 1
    assert body.sources[0].doc_id == doc_id
    assert body.sources[0].title == "Post-Matric Scholarship 2026"
    assert body.sources[0].page_number == 1
    assert body.sources[0].official_source_url == "https://scholarships.gov.in/guidelines.pdf"

    # Level 4: No retrieved passages + AI unavailable -> Safe service-unavailable fallback
    res_empty = pipe_ext.ask("q3", "completely_unrelated_xyz_query_token_999")
    assert res_empty.response.success is False
    assert res_empty.response.status == "fallback"
    assert res_empty.response.ai_generated is False
    assert res_empty.response.fallback is True
    assert res_empty.response.sources == []


def test_readiness_separates_app_health_from_ai_provider(test_env):
    client = test_env["client"]
    # In test_env default config, GEMINI_API_KEY is unset -> primary is unconfigured, DB & vector store are ok
    r = client.get("/health/ready")
    assert r.status_code == 200
    data = r.json()
    assert data["database"] == "ok"
    assert data["vector_store"]["status"] == "ok"
    assert "ai_provider" in data
    assert data["status"] in {"ready", "degraded"}
