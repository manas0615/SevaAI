from datetime import date
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import get_embedding_service, get_vector_store
from app.core.logging import get_logger
from app.core.security import get_current_user, require_admin
from app.db.database import get_db
from app.models.db_models import Document, IngestionJob, User
from app.models.schemas import (
    DocumentDetailOut,
    DocumentListResponse,
    DocumentMetadataUpdate,
    DocumentOut,
    IngestionJobOut,
    UrlIngestRequest,
)
from app.rag.embeddings import EmbeddingService
from app.rag.vector_store import FaissVectorStore
from app.services.ingestion_service import (
    process_document_job,
    save_pdf_to_storage,
    validate_pdf_bytes,
)
from app.utils.url_security import UnsafeUrlError, fetch_validated_pdf

router = APIRouter(prefix="/documents", tags=["documents"])
logger = get_logger(__name__)


def _parse_optional_date(val: str | None, field_name: str) -> date | None:
    if not val or not val.strip():
        return None
    try:
        return date.fromisoformat(val.strip())
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid ISO date format for '{field_name}'. Expected YYYY-MM-DD.",
        ) from exc


@router.post("/upload", response_model=DocumentDetailOut, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(..., min_length=1, max_length=512),
    issuing_authority: str | None = Form(default=None, max_length=255),
    department: str | None = Form(default=None, max_length=255),
    scheme_name: str | None = Form(default=None, max_length=255),
    jurisdiction: str | None = Form(default=None, max_length=128),
    category: str | None = Form(default=None, max_length=128),
    language: str | None = Form(default="en", max_length=16),
    official_source_url: str | None = Form(default=None, max_length=1024),
    document_identifier: str | None = Form(default=None, max_length=255),
    publication_date: str | None = Form(default=None),
    effective_date: str | None = Form(default=None),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
    vector_store: FaissVectorStore = Depends(get_vector_store),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
) -> DocumentDetailOut:
    settings = get_settings()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    content = await file.read()

    try:
        checksum = validate_pdf_bytes(content, file.content_type, max_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    existing = db.query(Document).filter(Document.sha256_checksum == checksum).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate document already exists (document_id={existing.id}).",
        )

    pub_date = _parse_optional_date(publication_date, "publication_date")
    eff_date = _parse_optional_date(effective_date, "effective_date")

    stored_path = save_pdf_to_storage(content, file.filename)
    doc = Document(
        title=title.strip(),
        issuing_authority=issuing_authority.strip() if issuing_authority else None,
        department=department.strip() if department else None,
        scheme_name=scheme_name.strip() if scheme_name else None,
        jurisdiction=jurisdiction.strip() if jurisdiction else None,
        category=category.strip() if category else None,
        language=(language or "en").strip().lower(),
        official_source_url=official_source_url.strip() if official_source_url else None,
        document_identifier=document_identifier.strip() if document_identifier else None,
        sha256_checksum=checksum,
        version=1,
        publication_date=pub_date,
        effective_date=eff_date,
        processing_status="pending",
        storage_ref=str(stored_path),
        original_filename=file.filename,
        file_size_bytes=len(content),
    )
    db.add(doc)
    db.flush()

    job = IngestionJob(document_id=doc.id, status="pending")
    db.add(job)
    db.commit()
    db.refresh(doc)

    background_tasks.add_task(process_document_job, doc.id, job.id, vector_store, embedding_service)
    return DocumentDetailOut.model_validate(doc)


@router.post("/ingest-url", response_model=DocumentDetailOut, status_code=status.HTTP_202_ACCEPTED)
def ingest_from_url(
    payload: UrlIngestRequest,
    background_tasks: BackgroundTasks,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
    vector_store: FaissVectorStore = Depends(get_vector_store),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
) -> DocumentDetailOut:
    settings = get_settings()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    try:
        content = fetch_validated_pdf(payload.url, max_bytes=max_bytes)
        checksum = validate_pdf_bytes(content, "application/pdf", max_bytes)
    except UnsafeUrlError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.warning("url_ingest_fetch_failed", extra={"extra_data": {"error_type": type(exc).__name__}})
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to download PDF from approved source URL.",
        ) from exc

    existing = db.query(Document).filter(Document.sha256_checksum == checksum).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate document already exists (document_id={existing.id}).",
        )

    filename = Path(payload.url.split("?")[0]).name or "official_document.pdf"
    stored_path = save_pdf_to_storage(content, filename)

    doc = Document(
        title=payload.title.strip(),
        issuing_authority=payload.issuing_authority,
        department=payload.department,
        scheme_name=payload.scheme_name,
        jurisdiction=payload.jurisdiction,
        category=payload.category,
        language=(payload.language or "en").strip().lower(),
        official_source_url=payload.url.strip(),
        document_identifier=payload.document_identifier,
        sha256_checksum=checksum,
        version=1,
        publication_date=payload.publication_date,
        effective_date=payload.effective_date,
        processing_status="pending",
        storage_ref=str(stored_path),
        original_filename=filename,
        file_size_bytes=len(content),
    )
    db.add(doc)
    db.flush()

    job = IngestionJob(document_id=doc.id, status="pending")
    db.add(job)
    db.commit()
    db.refresh(doc)

    background_tasks.add_task(process_document_job, doc.id, job.id, vector_store, embedding_service)
    return DocumentDetailOut.model_validate(doc)


@router.get("", response_model=DocumentListResponse)
def list_documents(
    category: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    query = db.query(Document)
    if current_user.role != "admin":
        query = query.filter(Document.processing_status == "indexed")
    elif status_filter:
        query = query.filter(Document.processing_status == status_filter)

    if category:
        query = query.filter(Document.category.ilike(category))
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Document.title.ilike(pattern),
                Document.scheme_name.ilike(pattern),
                Document.issuing_authority.ilike(pattern),
                Document.department.ilike(pattern),
            )
        )

    docs = query.order_by(Document.created_at.desc()).all()
    return DocumentListResponse(
        items=[DocumentOut.model_validate(d) for d in docs],
        total=len(docs),
    )


@router.get("/{document_id}", response_model=DocumentDetailOut)
def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentDetailOut:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    if current_user.role != "admin" and doc.processing_status != "indexed":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return DocumentDetailOut.model_validate(doc)


@router.get("/{document_id}/status", response_model=IngestionJobOut)
def get_document_status(
    document_id: str,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IngestionJobOut:
    job = (
        db.query(IngestionJob)
        .filter(IngestionJob.document_id == document_id)
        .order_by(IngestionJob.started_at.desc())
        .first()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingestion job not found")
    return IngestionJobOut.model_validate(job)


@router.patch("/{document_id}", response_model=DocumentOut)
def update_document_metadata(
    document_id: str,
    payload: DocumentMetadataUpdate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
    vector_store: FaissVectorStore = Depends(get_vector_store),
) -> DocumentOut:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(doc, key, value)
    db.commit()
    db.refresh(doc)
    vector_store.update_doc_metadata(doc.id, updates)
    return DocumentOut.model_validate(doc)


@router.post("/{document_id}/reprocess", response_model=DocumentDetailOut, status_code=status.HTTP_202_ACCEPTED)
def reprocess_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
    vector_store: FaissVectorStore = Depends(get_vector_store),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
) -> DocumentDetailOut:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    doc.version += 1
    doc.processing_status = "pending"
    job = IngestionJob(document_id=doc.id, status="pending")
    db.add(job)
    db.commit()
    db.refresh(doc)

    background_tasks.add_task(process_document_job, doc.id, job.id, vector_store, embedding_service)
    return DocumentDetailOut.model_validate(doc)


@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
    vector_store: FaissVectorStore = Depends(get_vector_store),
) -> dict:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    removed_vectors = vector_store.delete_by_doc_id(doc.id)
    pdf_path = Path(doc.storage_ref)
    if pdf_path.exists():
        try:
            pdf_path.unlink()
        except OSError:
            logger.warning("pdf_file_unlink_failed", extra={"extra_data": {"path": str(pdf_path)}})

    db.delete(doc)
    db.commit()
    return {"success": True, "deleted_document_id": document_id, "removed_vectors": removed_vectors}
