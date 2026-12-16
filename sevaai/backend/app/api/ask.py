import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import get_rag_pipeline
from app.core.logging import get_logger
from app.core.rate_limit import rate_limit_ask
from app.core.security import get_current_user
from app.db.database import get_db
from app.models.db_models import QueryLog, User
from app.models.schemas import AskRequest, AskResponse
from app.rag.pipeline import RagPipeline

router = APIRouter(prefix="/ask", tags=["ask"])
logger = get_logger(__name__)


@router.post("", response_model=AskResponse, dependencies=[Depends(rate_limit_ask)])
def ask_question(
    payload: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    pipeline: RagPipeline = Depends(get_rag_pipeline),
) -> AskResponse:
    settings = get_settings()
    query_id = str(uuid.uuid4())
    try:
        result = pipeline.ask(
            query_id=query_id,
            query=payload.query,
            target_language=payload.target_language,
            top_k=payload.top_k,
            category=payload.category,
            language_filter=payload.language_filter,
            doc_id=payload.doc_id,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("rag_pipeline_error", extra={"extra_data": {"query_id": query_id, "error_type": type(exc).__name__}})
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Question-answering service is temporarily unavailable.",
        ) from exc

    log = QueryLog(
        id=query_id,
        user_id=current_user.id,
        query_length=len(payload.query),
        source_language=result.source_language,
        target_language=result.target_language,
        response_language=result.response.meta.response_language,
        model_name=settings.gemini_model,
        retrieval_count=result.retrieval_count,
        min_similarity=result.min_similarity,
        max_similarity=result.max_similarity,
        threshold_passed=result.threshold_passed,
        fallback_reason=result.fallback_reason,
        latency_ms=result.latency_ms,
    )
    db.add(log)
    db.commit()
    return result.response
