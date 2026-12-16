import shutil

import pytest

from tests.conftest import make_digital_pdf, make_scanned_image_pdf
from tests.test_auth import get_token


def test_non_admin_forbidden_on_document_mutations(test_env):
    client = test_env["client"]
    token = get_token(client, "citizen@example.com", "CitizenPass123!")
    pdf_bytes = make_digital_pdf("Sample scheme content")

    resp = client.post(
        "/api/v1/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("scheme.pdf", pdf_bytes, "application/pdf")},
        data={"title": "Test Scheme"},
    )
    assert resp.status_code == 403

    url_resp = client.post(
        "/api/v1/documents/ingest-url",
        headers={"Authorization": f"Bearer {token}"},
        json={"url": "https://scholarships.gov.in/test.pdf", "title": "Test"},
    )
    assert url_resp.status_code == 403


def test_upload_dedup_metadata_reprocess_and_delete(test_env):
    client = test_env["client"]
    admin_token = get_token(client, "admin@sevaai.gov.in", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_token}"}

    pdf_bytes = make_digital_pdf(
        "Post-Matric Scholarship eligibility requires family income below INR 250000 and Aadhaar card."
    )

    # Upload
    up = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("scholarship.pdf", pdf_bytes, "application/pdf")},
        data={
            "title": "Post-Matric Scholarship 2026",
            "issuing_authority": "Ministry of Social Justice",
            "category": "scholarship",
            "language": "en",
            "official_source_url": "https://scholarships.gov.in/guidelines.pdf",
        },
    )
    assert up.status_code == 202, up.text
    doc_id = up.json()["id"]

    # Duplicate checksum rejected
    dup = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("scholarship_copy.pdf", pdf_bytes, "application/pdf")},
        data={"title": "Duplicate"},
    )
    assert dup.status_code == 409

    # BackgroundTasks run in TestClient before returning; verify indexed status
    detail = client.get(f"/api/v1/documents/{doc_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["processing_status"] == "indexed"
    assert detail.json()["chunk_count"] >= 1
    assert test_env["vector_store"].index.ntotal >= 1

    status_resp = client.get(f"/api/v1/documents/{doc_id}/status", headers=headers)
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "completed"

    # Update metadata
    patch = client.patch(
        f"/api/v1/documents/{doc_id}",
        headers=headers,
        json={"department": "Dept of Social Justice"},
    )
    assert patch.status_code == 200
    assert patch.json()["department"] == "Dept of Social Justice"

    # Reprocess bumps version to 2
    reproc = client.post(f"/api/v1/documents/{doc_id}/reprocess", headers=headers)
    assert reproc.status_code == 202
    assert reproc.json()["version"] == 2

    # Delete cleans up DB and vectors
    delete = client.delete(f"/api/v1/documents/{doc_id}", headers=headers)
    assert delete.status_code == 200
    assert delete.json()["removed_vectors"] >= 1
    assert test_env["vector_store"].index.ntotal == 0


def test_invalid_pdf_and_ssrf_url_blocked(test_env):
    client = test_env["client"]
    admin_token = get_token(client, "admin@sevaai.gov.in", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Invalid magic bytes
    bad = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("fake.pdf", b"NOTAPDFCONTENT", "application/pdf")},
        data={"title": "Fake PDF"},
    )
    assert bad.status_code == 400

    # SSRF / unapproved domain tests
    for bad_url in [
        "http://127.0.0.1:8000/secret.pdf",
        "http://169.254.169.254/latest/meta-data",
        "https://evil.example.com/payload.pdf",
    ]:
        r = client.post(
            "/api/v1/documents/ingest-url",
            headers=headers,
            json={"url": bad_url, "title": "Blocked"},
        )
        assert r.status_code == 400


@pytest.mark.skipif(not shutil.which("tesseract"), reason="Tesseract binary not installed")
def test_scanned_pdf_ocr_fallback(test_env):
    client = test_env["client"]
    admin_token = get_token(client, "admin@sevaai.gov.in", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_token}"}

    scanned_pdf = make_scanned_image_pdf("National Health Scheme Eligibility Card 2026")
    up = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("scanned.pdf", scanned_pdf, "application/pdf")},
        data={"title": "Scanned Health Notice", "category": "health"},
    )
    assert up.status_code == 202
    doc_id = up.json()["id"]
    detail = client.get(f"/api/v1/documents/{doc_id}", headers=headers).json()
    assert detail["processing_status"] == "indexed"
    assert detail["chunk_count"] >= 1


def test_faiss_persistence_across_restart_and_interrupted_job_recovery(test_env):
    from app.models.db_models import Document, IngestionJob
    from app.rag.vector_store import FaissVectorStore
    from app.services.ingestion_service import recover_interrupted_jobs

    client = test_env["client"]
    admin_token = get_token(client, "admin@sevaai.gov.in", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_token}"}

    pdf_bytes = make_digital_pdf("Persistent health benefit scheme for senior citizens.")
    up = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("persist.pdf", pdf_bytes, "application/pdf")},
        data={"title": "Senior Health Scheme", "category": "health"},
    )
    assert up.status_code == 202
    doc_id = up.json()["id"]

    # Simulate restart by instantiating a fresh FaissVectorStore from disk
    reloaded = FaissVectorStore()
    assert reloaded.index.ntotal >= 1
    assert any(m["doc_id"] == doc_id for m in reloaded.metadata)

    # Delete and verify persistence after reload
    del_resp = client.delete(f"/api/v1/documents/{doc_id}", headers=headers)
    assert del_resp.status_code == 200
    reloaded_after_del = FaissVectorStore()
    assert reloaded_after_del.index.ntotal == 0

    # Simulate interrupted job left in 'processing' state before restart
    with test_env["db_session_factory"]() as db:
        stale_doc = Document(
            title="Interrupted Doc",
            sha256_checksum="stale-checksum-123",
            processing_status="processing",
            storage_ref="/tmp/nonexistent.pdf",
        )
        db.add(stale_doc)
        db.flush()
        stale_job = IngestionJob(document_id=stale_doc.id, status="processing")
        db.add(stale_job)
        db.commit()
        stale_doc_id = stale_doc.id

    recovered = recover_interrupted_jobs()
    assert recovered == 1

    with test_env["db_session_factory"]() as db:
        d = db.query(Document).filter(Document.id == stale_doc_id).first()
        j = db.query(IngestionJob).filter(IngestionJob.document_id == stale_doc_id).first()
        assert d.processing_status == "failed"
        assert j.status == "failed"
        assert "Interrupted by server restart" in (j.failure_reason or "")
