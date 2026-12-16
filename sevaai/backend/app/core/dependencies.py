from functools import lru_cache

from app.rag.embeddings import EmbeddingService
from app.rag.pipeline import RagPipeline
from app.rag.retriever import Retriever
from app.rag.vector_store import FaissVectorStore
from app.services.ai_provider import OpenAICompatibleProvider
from app.services.gemini_service import GeminiService
from app.services.translation_service import TranslationService


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()


@lru_cache
def get_vector_store() -> FaissVectorStore:
    return FaissVectorStore()


@lru_cache
def get_gemini_service() -> GeminiService:
    return GeminiService()


@lru_cache
def get_secondary_ai_provider() -> OpenAICompatibleProvider:
    return OpenAICompatibleProvider()


@lru_cache
def get_translation_service() -> TranslationService:
    return TranslationService(gemini_service=get_gemini_service())


@lru_cache
def get_retriever() -> Retriever:
    return Retriever(
        embedding_service=get_embedding_service(),
        vector_store=get_vector_store(),
    )


@lru_cache
def get_rag_pipeline() -> RagPipeline:
    return RagPipeline(
        retriever=get_retriever(),
        gemini_service=get_gemini_service(),
        secondary_provider=get_secondary_ai_provider(),
        translation_service=get_translation_service(),
    )
