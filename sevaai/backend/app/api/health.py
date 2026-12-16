from fastapi import APIRouter, Depends

from app.core.dependencies import get_gemini_service, get_secondary_ai_provider, get_vector_store
from app.db.database import engine
from app.rag.vector_store import FaissVectorStore
from app.services.ai_provider import OpenAICompatibleProvider
from app.services.gemini_service import GeminiService

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def health() -> dict:
    return {"status": "ok"}


@router.get("/ready")
def readiness(
    vector_store: FaissVectorStore = Depends(get_vector_store),
    gemini: GeminiService = Depends(get_gemini_service),
    secondary: OpenAICompatibleProvider = Depends(get_secondary_ai_provider),
) -> dict:
    db_status = "ok"
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
    except Exception:
        db_status = "error"

    primary_status = gemini.health_status()
    secondary_status = secondary.health_status()
    ai_overall = (
        "healthy"
        if primary_status == "healthy"
        else ("degraded" if secondary_status == "healthy" else primary_status)
    )

    overall = "not_ready" if db_status != "ok" else ("degraded" if ai_overall != "healthy" else "ready")
    return {
        "status": overall,
        "database": db_status,
        "vector_store": {
            "status": "ok",
            "vectors": int(vector_store.index.ntotal),
        },
        "ai_provider": {
            "status": ai_overall,
            "primary": primary_status,
            "secondary": secondary_status,
        },
    }
