"""Real PostgreSQL integration smoke verification (run against PostgreSQL 16)."""
import os
import sys

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.models.db_models import Document, IngestionJob


def main() -> int:
    db_url = os.environ.get("DATABASE_URL", "")
    if not db_url.startswith("postgresql"):
        print("Error: DATABASE_URL must point to PostgreSQL.", file=sys.stderr)
        return 1

    get_settings.cache_clear()
    engine = create_engine(db_url, future=True)

    # 1. Connectivity check
    with engine.connect() as conn:
        val = conn.execute(text("SELECT 1")).scalar_one()
        assert val == 1

    # 2. Schema & index verification after Alembic upgrade head
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    expected_tables = {"alembic_version", "users", "documents", "ingestion_jobs", "query_logs"}
    missing = expected_tables - tables
    assert not missing, f"Missing expected PostgreSQL tables: {missing}"

    user_indexes = {idx["name"] for idx in inspector.get_indexes("users")}
    doc_indexes = {idx["name"] for idx in inspector.get_indexes("documents")}
    assert "ix_users_email" in user_indexes
    assert "ix_documents_sha256_checksum" in doc_indexes

    # 3. Transaction rollback & FK constraint verification
    from app.db.database import SessionLocal

    db = SessionLocal()
    try:
        bad_job = IngestionJob(document_id="00000000-0000-0000-0000-000000000000", status="pending")
        db.add(bad_job)
        try:
            db.commit()
            raise AssertionError("Expected IntegrityError for nonexistent document_id FK")
        except IntegrityError:
            db.rollback()

        # Verify document + cascading job persistence
        doc = Document(
            title="Postgres Integration Test Document",
            issuing_authority="Test Authority",
            category="scholarship",
            sha256_checksum="pg-smoke-sha256-checksum-0001",
            storage_ref="/tmp/pg_smoke.pdf",
            processing_status="indexed",
            chunk_count=5,
            page_count=2,
        )
        db.add(doc)
        db.flush()
        job = IngestionJob(document_id=doc.id, status="completed", stats={"chunk_count": 5})
        db.add(job)
        db.commit()

        fetched = db.query(Document).filter(Document.id == doc.id).first()
        assert fetched is not None and fetched.title == "Postgres Integration Test Document"
        db.delete(fetched)
        db.commit()
    finally:
        db.close()

    # 4. API register & login against PostgreSQL
    from app.main import app

    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={"email": "pg_citizen@example.com", "password": "PgPassword123!", "full_name": "PG Citizen"},
        )
        assert reg.status_code == 201, reg.text
        tok = client.post(
            "/api/v1/auth/token",
            data={"username": "pg_citizen@example.com", "password": "PgPassword123!"},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        assert tok.status_code == 200, tok.text

    print("POSTGRES_INTEGRATION_PASS: tables, indexes, FK, transactions, auth, and documents verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
