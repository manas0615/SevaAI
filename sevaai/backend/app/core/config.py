from functools import lru_cache
from typing import List

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = "SevaAI"
    environment: str = "development"
    debug: bool = False
    api_prefix: str = "/api/v1"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"
    allowed_origins_raw: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000,http://localhost:8000,http://127.0.0.1:8000",
        alias="ALLOWED_ORIGINS",
    )

    secret_key: str = Field(default="change-me", alias="SECRET_KEY")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=30, alias="ACCESS_TOKEN_EXPIRE_MINUTES")

    database_url: str = Field(
        default="sqlite:///./sevaai.db",
        alias="DATABASE_URL",
    )

    pdf_data_dir: str = Field(default="data/pdfs", alias="PDF_DATA_DIR")
    vector_store_dir: str = Field(default="vector_store/faiss_index", alias="VECTOR_STORE_DIR")
    max_upload_size_mb: int = Field(default=20, alias="MAX_UPLOAD_SIZE_MB")
    allowed_ingest_domains_raw: str = Field(
        default=".gov.in,.nic.in",
        alias="ALLOWED_INGEST_DOMAINS",
    )

    embedding_model: str = Field(default="all-MiniLM-L6-v2", alias="EMBEDDING_MODEL")
    gemini_model: str = Field(default="gemini-4-hydrogen", alias="GEMINI_MODEL")
    gemini_thinking_level: str = Field(default="medium", alias="GEMINI_THINKING_LEVEL")
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    gemini_timeout_seconds: int = Field(default=30, alias="GEMINI_TIMEOUT_SECONDS")
    gemini_max_retries: int = Field(default=2, alias="GEMINI_MAX_RETRIES")
    secondary_ai_base_url: str | None = Field(default=None, alias="SECONDARY_AI_BASE_URL")
    secondary_ai_api_key: str | None = Field(default=None, alias="SECONDARY_AI_API_KEY")
    secondary_ai_model: str | None = Field(default=None, alias="SECONDARY_AI_MODEL")
    vector_dimension: int = Field(default=384, alias="VECTOR_DIMENSION")

    chunk_size_words: int = Field(default=160, alias="CHUNK_SIZE_WORDS")
    chunk_overlap_words: int = Field(default=35, alias="CHUNK_OVERLAP_WORDS")
    ocr_enabled: bool = Field(default=True, alias="OCR_ENABLED")
    ocr_languages: str = Field(default="eng+hin+mar", alias="OCR_LANGUAGES")

    similarity_threshold: float = Field(default=0.35, alias="SIMILARITY_THRESHOLD")
    retrieval_k: int = Field(default=8, validation_alias=AliasChoices("TOP_K", "RETRIEVAL_K"))
    min_context_chunks: int = Field(default=1, alias="MIN_CONTEXT_CHUNKS")
    max_context_chars: int = Field(default=12000, alias="MAX_CONTEXT_CHARS")
    strict_rag: bool = Field(default=True, alias="STRICT_RAG")

    rate_limit_auth_per_minute: int = Field(default=20, alias="RATE_LIMIT_AUTH_PER_MINUTE")
    rate_limit_ask_per_minute: int = Field(default=30, alias="RATE_LIMIT_ASK_PER_MINUTE")

    translation_provider: str = Field(default="local", alias="TRANSLATION_PROVIDER")
    default_language: str = Field(default="en", alias="DEFAULT_LANGUAGE")
    supported_languages_raw: str = Field(
        default="en,hi,mr",
        alias="SUPPORTED_LANGUAGES",
    )

    fallback_message: str = Field(
        default="I cannot answer this question from the approved knowledge base.",
        alias="FALLBACK_MESSAGE",
    )

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.environment.strip().lower() == "production":
            if not self.secret_key or self.secret_key == "change-me" or len(self.secret_key) < 32:
                raise ValueError(
                    "SECRET_KEY must be configured with at least 32 characters in production."
                )
        return self

    @property
    def allowed_origins(self) -> List[str]:
        return [item.strip() for item in self.allowed_origins_raw.split(",") if item.strip()]

    @property
    def supported_languages(self) -> List[str]:
        return [item.strip() for item in self.supported_languages_raw.split(",") if item.strip()]

    @property
    def allowed_ingest_domains(self) -> List[str]:
        return [item.strip().lower() for item in self.allowed_ingest_domains_raw.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
