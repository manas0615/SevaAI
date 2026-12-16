from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ErrorResponse(BaseModel):
    detail: str
    error_code: str | None = None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    full_name: str | None = None
    role: str
    is_active: bool
    created_at: datetime


class AskRequest(BaseModel):
    query: str = Field(min_length=3, max_length=4000)
    target_language: str | None = Field(default=None, max_length=16)
    top_k: int | None = Field(default=None, ge=1, le=20)
    category: str | None = Field(default=None, max_length=128)
    language_filter: str | None = Field(default=None, max_length=16)
    doc_id: str | None = Field(default=None, max_length=64)


class SourceChunk(BaseModel):
    doc_id: str
    chunk_id: str
    title: str | None = None
    issuing_authority: str | None = None
    official_source_url: str | None = None
    source_ref: str | None = None
    page_number: int | None = None
    version: int | None = None
    score: float
    text: str


class AskMeta(BaseModel):
    source_language: str
    normalized_language: str
    response_language: str
    similarity_threshold: float
    max_similarity: float
    min_similarity: float
    retrieval_count: int
    threshold_passed: bool
    translated_query: bool
    translated_response: bool
    latency_ms: int


class StructuredAnswer(BaseModel):
    overview: str | None = None
    eligibility: str | None = None
    documents: list[str] | None = None
    next_steps: list[str] | None = None
    source: list[str] | None = None


class AskResponse(BaseModel):
    success: bool
    status: str
    ai_generated: bool = False
    fallback: bool = False
    provider_status: str = "healthy"
    query_id: str
    answer: StructuredAnswer
    fallback_reason: str | None = None
    sources: list[SourceChunk]
    meta: AskMeta


class DocumentMetadataUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=512)
    issuing_authority: str | None = Field(default=None, max_length=255)
    department: str | None = Field(default=None, max_length=255)
    scheme_name: str | None = Field(default=None, max_length=255)
    jurisdiction: str | None = Field(default=None, max_length=128)
    category: str | None = Field(default=None, max_length=128)
    language: str | None = Field(default=None, max_length=16)
    official_source_url: str | None = Field(default=None, max_length=1024)
    document_identifier: str | None = Field(default=None, max_length=255)
    publication_date: date | None = None
    effective_date: date | None = None
    last_updated_date: date | None = None


class UrlIngestRequest(BaseModel):
    url: str = Field(min_length=8, max_length=1024)
    title: str = Field(min_length=1, max_length=512)
    issuing_authority: str | None = Field(default=None, max_length=255)
    department: str | None = Field(default=None, max_length=255)
    scheme_name: str | None = Field(default=None, max_length=255)
    jurisdiction: str | None = Field(default=None, max_length=128)
    category: str | None = Field(default=None, max_length=128)
    language: str | None = Field(default="en", max_length=16)
    document_identifier: str | None = Field(default=None, max_length=255)
    publication_date: date | None = None
    effective_date: date | None = None


class IngestionJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    status: str
    started_at: datetime
    completed_at: datetime | None = None
    failure_reason: str | None = None
    stats: dict[str, Any] = Field(default_factory=dict)


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    issuing_authority: str | None = None
    department: str | None = None
    scheme_name: str | None = None
    jurisdiction: str | None = None
    category: str | None = None
    language: str | None = None
    official_source_url: str | None = None
    document_identifier: str | None = None
    sha256_checksum: str
    version: int
    publication_date: date | None = None
    effective_date: date | None = None
    last_updated_date: date | None = None
    ingestion_timestamp: datetime | None = None
    processing_status: str
    original_filename: str | None = None
    file_size_bytes: int
    chunk_count: int
    page_count: int
    extraction_warnings: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class DocumentDetailOut(DocumentOut):
    jobs: list[IngestionJobOut] = Field(default_factory=list)


class DocumentListResponse(BaseModel):
    items: list[DocumentOut]
    total: int
