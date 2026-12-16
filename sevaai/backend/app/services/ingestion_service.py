from __future__ import annotations

import hashlib
from pathlib import Path
import re
import time
import uuid

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.database import SessionLocal
from app.models.db_models import Document, IngestionJob, utc_now
from app.rag.embeddings import EmbeddingService
from app.rag.vector_store import FaissVectorStore
from app.utils.chunking import chunk_pages, extract_pdf_pages

logger = get_logger(__name__)
PDF_MAGIC_HEADER = b"%PDF-"


def sanitize_filename(filename: str | None) -> str:
    base = Path(filename or "document.pdf").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    if not cleaned:
        cleaned = "document.pdf"
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned}.pdf"
    return cleaned[:120]


def validate_pdf_bytes(content: bytes, content_type: str | None, max_size_bytes: int) -> str:
    if not content:
        raise ValueError("Uploaded file is empty.")
    if len(content) > max_size_bytes:
        raise ValueError(f"File exceeds maximum allowed size of {max_size_bytes // (1024 * 1024)} MB.")
    if content_type and content_type.lower() not in {"application/pdf", "application/x-pdf", "application/octet-stream"}:
        raise ValueError(f"Unsupported MIME type: {content_type}. Only PDF files are accepted.")
    if not content[:5] == PDF_MAGIC_HEADER:
        raise ValueError("Invalid PDF signature. File must start with %PDF- magic bytes.")
    return hashlib.sha256(content).hexdigest()


def save_pdf_to_storage(content: bytes, original_filename: str | None) -> Path:
    settings = get_settings()
    pdf_dir = Path(settings.pdf_data_dir)
    pdf_dir.mkdir(parents=True, exist_ok=True)
    safe_name = sanitize_filename(original_filename)
    target = pdf_dir / f"{uuid.uuid4().hex}_{safe_name}"
    target.write_bytes(content)
    return target


def process_document_job(
    document_id: str,
    job_id: str,
    vector_store: FaissVectorStore,
    embedding_service: EmbeddingService,
) -> None:
    started = time.perf_counter()
    db: Session = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        job = db.query(IngestionJob).filter(IngestionJob.id == job_id).first()
        if not doc or not job:
            return

        doc.processing_status = "processing"
        job.status = "processing"
        db.commit()

        pdf_path = Path(doc.storage_ref)
        if not pdf_path.exists():
            raise FileNotFoundError(f"Stored PDF not found: {pdf_path}")

        extraction = extract_pdf_pages(pdf_path)
        chunks = chunk_pages(
            doc_id=doc.id,
            pages=extraction.pages,
            version=doc.version,
        )
        if not chunks:
            raise ValueError("No indexable text chunks extracted from PDF.")

        texts = [c.text for c in chunks]
        embeddings = embedding_service.embed_texts(texts)

        metadatas = [
            {
                "doc_id": doc.id,
                "chunk_id": c.chunk_id,
                "page_number": c.page_number,
                "version": doc.version,
                "title": doc.title,
                "issuing_authority": doc.issuing_authority,
                "category": doc.category,
                "language": doc.language,
                "official_source_url": doc.official_source_url,
                "text": c.text,
                "source_path": str(pdf_path),
            }
            for c in chunks
        ]

        # Replace any stale vectors for this document atomically before adding new version chunks
        vector_store.delete_by_doc_id(doc.id)
        indexed_count = vector_store.add(embeddings, metadatas)

        duration_ms = int((time.perf_counter() - started) * 1000)
        doc.processing_status = "indexed"
        doc.chunk_count = indexed_count
        doc.page_count = extraction.page_count
        doc.extraction_warnings = extraction.warnings
        doc.ingestion_timestamp = utc_now()

        job.status = "completed"
        job.completed_at = utc_now()
        job.failure_reason = None
        job.stats = {
            "page_count": extraction.page_count,
            "ocr_pages": extraction.ocr_pages,
            "chunk_count": indexed_count,
            "duration_ms": duration_ms,
        }
        db.commit()
        logger.info(
            "document_indexed",
            extra={"extra_data": {"document_id": doc.id, "chunks": indexed_count, "duration_ms": duration_ms}},
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("document_ingestion_failed", extra={"extra_data": {"document_id": document_id}})
        db.rollback()
        doc = db.query(Document).filter(Document.id == document_id).first()
        job = db.query(IngestionJob).filter(IngestionJob.id == job_id).first()
        if doc:
            doc.processing_status = "failed"
        if job:
            job.status = "failed"
            job.completed_at = utc_now()
            job.failure_reason = str(exc)[:500]
        db.commit()
    finally:
        db.close()


def recover_interrupted_jobs() -> int:
    """Mark any stale pending/processing documents and jobs as failed on startup."""
    db: Session = SessionLocal()
    try:
        stale_docs = (
            db.query(Document)
            .filter(Document.processing_status.in_(["pending", "processing"]))
            .all()
        )
        stale_jobs = (
            db.query(IngestionJob)
            .filter(IngestionJob.status.in_(["pending", "processing"]))
            .all()
        )
        for doc in stale_docs:
            doc.processing_status = "failed"
        for job in stale_jobs:
            job.status = "failed"
            job.completed_at = utc_now()
            job.failure_reason = "Interrupted by server restart; please reprocess."
        if stale_docs or stale_jobs:
            db.commit()
            logger.warning(
                "recovered_interrupted_jobs",
                extra={"extra_data": {"documents": len(stale_docs), "jobs": len(stale_jobs)}},
            )
        return len(stale_docs)
    finally:
        db.close()
