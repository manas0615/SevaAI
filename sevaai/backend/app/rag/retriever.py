from dataclasses import dataclass

from app.core.config import get_settings
from app.rag.embeddings import EmbeddingService
from app.rag.vector_store import FaissVectorStore


@dataclass
class RetrievedChunk:
    doc_id: str
    chunk_id: str
    source_ref: str | None
    page_number: int | None
    text: str
    score: float
    title: str | None = None
    issuing_authority: str | None = None
    official_source_url: str | None = None
    version: int | None = None


class Retriever:
    def __init__(
        self,
        embedding_service: EmbeddingService | None = None,
        vector_store: FaissVectorStore | None = None,
    ) -> None:
        settings = get_settings()
        self.embedding_service = embedding_service or EmbeddingService()
        self.vector_store = vector_store or FaissVectorStore()
        self.similarity_threshold = settings.similarity_threshold

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        category: str | None = None,
        language_filter: str | None = None,
        doc_id: str | None = None,
    ) -> list[RetrievedChunk]:
        settings = get_settings()
        k = top_k or settings.retrieval_k
        vector = self.embedding_service.embed_text(query)
        hits = self.vector_store.search(
            vector,
            top_k=k,
            category=category,
            language_filter=language_filter,
            doc_id=doc_id,
        )

        chunks: list[RetrievedChunk] = []
        seen_texts: set[tuple[str, int | None, str]] = set()
        for hit in hits:
            score = float(hit.score)
            if score < self.similarity_threshold:
                continue
            dedup_key = (hit.doc_id, hit.page_number, hit.text[:160])
            if dedup_key in seen_texts:
                continue
            seen_texts.add(dedup_key)
            chunks.append(
                RetrievedChunk(
                    doc_id=hit.doc_id,
                    chunk_id=hit.chunk_id,
                    source_ref=hit.source_path,
                    page_number=hit.page_number,
                    text=hit.text,
                    score=score,
                    title=hit.title,
                    issuing_authority=hit.issuing_authority,
                    official_source_url=hit.official_source_url,
                    version=hit.version,
                )
            )
        return chunks
