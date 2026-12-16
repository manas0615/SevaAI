import hashlib
import io
import math
from pathlib import Path

import fitz
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.dependencies import get_embedding_service, get_rag_pipeline, get_vector_store
from app.core.rate_limit import rate_limiter
from app.core.security import hash_password
from app.db.database import Base, get_db
from app.models.db_models import User
from app.rag.pipeline import RagPipeline
from app.rag.retriever import Retriever
from app.rag.vector_store import FaissVectorStore
from app.services.translation_service import TranslationService


class FakeEmbeddingService:
    """Deterministic 384-dim normalized bag-of-words hash embedder for offline tests."""

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    def embed_text(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for tok in text.lower().split():
            h = int(hashlib.sha256(tok.encode("utf-8")).hexdigest(), 16)
            vec[h % self.dim] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_text(t) for t in texts]


class FakeGeminiService:
    def __init__(self) -> None:
        self.enabled = True
        self.mode = "grounded"  # grounded | fabricated_citation | fallback

    def generate_structured_answer(self, query: str, context: str, allowed_sources: list[str]) -> dict:
        if self.mode == "fallback":
            return {
                "overview": None,
                "eligibility": None,
                "documents": None,
                "next_steps": None,
                "source": None,
                "fallback": True,
                "reason": "insufficient_context",
            }
        if self.mode == "fabricated_citation":
            return {
                "overview": "Fake overview",
                "eligibility": "Anyone",
                "documents": ["ID Card"],
                "next_steps": ["Apply online"],
                "source": ["nonexistent-chunk-id"],
                "fallback": False,
                "reason": None,
            }
        first_id = allowed_sources[0] if allowed_sources else "unknown"
        return {
            "overview": "Post-Matric Scholarship provides financial assistance to eligible students.",
            "eligibility": "Students with family income below INR 250000 pursuing post-matriculation studies.",
            "documents": ["Income Certificate", "Aadhaar Card", "Previous Marksheet"],
            "next_steps": ["Register on the National Scholarship Portal", "Submit verified documents"],
            "source": [first_id],
            "fallback": False,
            "reason": None,
        }

    def translate_text(self, text: str, source_language: str, target_language: str) -> str | None:
        return None


def make_digital_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 72), text, fontsize=12)
    data = doc.tobytes()
    doc.close()
    return data


def make_scanned_image_pdf(text: str) -> bytes:
    img = Image.new("RGB", (900, 240), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((30, 80), text, fill="black")
    img_buf = io.BytesIO()
    img.save(img_buf, format="PNG")

    doc = fitz.open()
    page = doc.new_page(width=900, height=240)
    page.insert_image(fitz.Rect(0, 0, 900, 240), stream=img_buf.getvalue())
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def test_env(tmp_path: Path, monkeypatch):
    pdf_dir = tmp_path / "pdfs"
    vec_dir = tmp_path / "faiss_index"
    db_path = tmp_path / "test.db"

    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-with-at-least-32-characters")  # gitleaks:allow
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("PDF_DATA_DIR", str(pdf_dir))
    monkeypatch.setenv("VECTOR_STORE_DIR", str(vec_dir))
    monkeypatch.setenv("SIMILARITY_THRESHOLD", "0.05")
    monkeypatch.setenv("ALLOWED_ORIGINS", "http://localhost:3000")
    get_settings.cache_clear()
    rate_limiter.reset()

    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    # Patch SessionLocal used by background ingestion jobs
    import app.services.ingestion_service as ing_mod
    monkeypatch.setattr(ing_mod, "SessionLocal", TestingSessionLocal)

    fake_embed = FakeEmbeddingService()
    fake_store = FaissVectorStore()
    fake_gemini = FakeGeminiService()
    fake_retriever = Retriever(embedding_service=fake_embed, vector_store=fake_store)
    fake_pipeline = RagPipeline(
        retriever=fake_retriever,
        gemini_service=fake_gemini,
        translation_service=TranslationService(gemini_service=fake_gemini),
    )

    from app.main import app

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_embedding_service] = lambda: fake_embed
    app.dependency_overrides[get_vector_store] = lambda: fake_store
    app.dependency_overrides[get_rag_pipeline] = lambda: fake_pipeline

    with TestingSessionLocal() as db:
        admin = User(
            email="admin@sevaai.gov.in",
            full_name="Admin User",
            password_hash=hash_password("AdminPass123!"),
            role="admin",
            is_active=True,
        )
        citizen = User(
            email="citizen@example.com",
            full_name="Citizen User",
            password_hash=hash_password("CitizenPass123!"),
            role="user",
            is_active=True,
        )
        db.add_all([admin, citizen])
        db.commit()

    client = TestClient(app)
    yield {
        "client": client,
        "db_session_factory": TestingSessionLocal,
        "vector_store": fake_store,
        "gemini": fake_gemini,
        "embedder": fake_embed,
        "tmp_path": tmp_path,
    }

    app.dependency_overrides.clear()
    get_settings.cache_clear()
