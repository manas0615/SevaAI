from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import threading

import faiss
import numpy as np

from app.core.config import get_settings
from app.core.logging import get_logger
from app.rag.embeddings import EmbeddingService
from app.utils.chunking import chunk_pages, pdf_to_page_texts

logger = get_logger(__name__)


@dataclass
class VectorSearchResult:
    doc_id: str
    chunk_id: str
    page_number: int | None
    text: str
    score: float
    source_path: str
    title: str | None = None
    issuing_authority: str | None = None
    category: str | None = None
    language: str | None = None
    official_source_url: str | None = None
    version: int | None = None


class FaissVectorStore:
    def __init__(self) -> None:
        settings = get_settings()
        self.dimension = settings.vector_dimension
        self.store_dir = Path(settings.vector_store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)

        self.index_path = self.store_dir / "index.faiss"
        self.meta_path = self.store_dir / "metadata.json"
        self._lock = threading.RLock()

        self.index = faiss.IndexFlatIP(self.dimension)
        self.metadata: list[dict] = []
        self._load_if_exists()

    def _load_if_exists(self) -> None:
        with self._lock:
            if self.index_path.exists() and self.meta_path.exists():
                self.index = faiss.read_index(str(self.index_path))
                self.metadata = json.loads(self.meta_path.read_text(encoding="utf-8"))
                logger.info(
                    "vector_store_loaded",
                    extra={
                        "extra_data": {
                            "index_path": str(self.index_path),
                            "vectors": self.index.ntotal,
                            "metadata_count": len(self.metadata),
                        }
                    },
                )

    def save(self) -> None:
        with self._lock:
            faiss.write_index(self.index, str(self.index_path))
            self.meta_path.write_text(json.dumps(self.metadata, ensure_ascii=True), encoding="utf-8")

    def reset(self) -> None:
        with self._lock:
            self.index = faiss.IndexFlatIP(self.dimension)
            self.metadata = []
            self.save()

    def add(self, embeddings: list[list[float]], metadatas: list[dict]) -> int:
        if not embeddings:
            return 0
        vectors = np.asarray(embeddings, dtype=np.float32)
        if vectors.ndim != 2 or vectors.shape[1] != self.dimension:
            raise ValueError(
                f"Embedding dimension mismatch. expected={self.dimension} got={vectors.shape[1] if vectors.ndim == 2 else 'invalid'}"
            )
        with self._lock:
            self.index.add(vectors)
            self.metadata.extend(metadatas)
            self.save()
            return int(vectors.shape[0])

    def delete_by_doc_id(self, doc_id: str) -> int:
        """Remove all vectors belonging to doc_id and rebuild the flat IP index safely."""
        with self._lock:
            if not self.metadata or self.index.ntotal == 0:
                return 0
            keep_indices = [i for i, item in enumerate(self.metadata) if str(item.get("doc_id")) != doc_id]
            removed = len(self.metadata) - len(keep_indices)
            if removed == 0:
                return 0

            new_index = faiss.IndexFlatIP(self.dimension)
            if keep_indices:
                kept_vectors = np.vstack([self.index.reconstruct(i) for i in keep_indices]).astype(np.float32)
                new_index.add(kept_vectors)
            self.index = new_index
            self.metadata = [self.metadata[i] for i in keep_indices]
            self.save()
            return removed

    def update_doc_metadata(self, doc_id: str, updates: dict) -> int:
        with self._lock:
            updated = 0
            for item in self.metadata:
                if str(item.get("doc_id")) == doc_id:
                    item.update({k: v for k, v in updates.items() if k in {
                        "title", "issuing_authority", "category", "language", "official_source_url"
                    }})
                    updated += 1
            if updated:
                self.save()
            return updated

    def search(
        self,
        query_embedding: list[float],
        top_k: int,
        category: str | None = None,
        language_filter: str | None = None,
        doc_id: str | None = None,
    ) -> list[VectorSearchResult]:
        with self._lock:
            if self.index.ntotal == 0:
                return []
            query = np.asarray([query_embedding], dtype=np.float32)
            # Over-fetch when metadata filters are active so top_k filtered results can be found
            has_filter = any([category, language_filter, doc_id])
            fetch_k = min(self.index.ntotal, max(top_k * 5, 30) if has_filter else top_k)
            scores, indices = self.index.search(query, fetch_k)
            results: list[VectorSearchResult] = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < 0 or idx >= len(self.metadata):
                    continue
                item = self.metadata[idx]
                if doc_id and str(item.get("doc_id")) != doc_id:
                    continue
                if category and str(item.get("category") or "").lower() != category.lower():
                    continue
                if language_filter and str(item.get("language") or "").lower() != language_filter.lower():
                    continue
                results.append(
                    VectorSearchResult(
                        doc_id=str(item["doc_id"]),
                        chunk_id=str(item["chunk_id"]),
                        page_number=item.get("page_number"),
                        text=str(item["text"]),
                        score=float(score),
                        source_path=str(item.get("source_path", "")),
                        title=item.get("title"),
                        issuing_authority=item.get("issuing_authority"),
                        category=item.get("category"),
                        language=item.get("language"),
                        official_source_url=item.get("official_source_url"),
                        version=item.get("version"),
                    )
                )
                if len(results) >= top_k:
                    break
            return results

    def ingest_pdf_directory(
        self,
        embedding_service: EmbeddingService,
        pdf_directory: Path,
        overwrite: bool = True,
    ) -> dict:
        pdf_files = sorted(pdf_directory.rglob("*.pdf"))
        with self._lock:
            if overwrite:
                self.reset()

            all_texts: list[str] = []
            all_meta: list[dict] = []
            failed_files: list[dict[str, str]] = []
            for pdf in pdf_files:
                try:
                    pages = pdf_to_page_texts(pdf)
                    doc_id = pdf.stem
                    chunks = chunk_pages(doc_id=doc_id, pages=pages)
                    for chunk in chunks:
                        all_texts.append(chunk.text)
                        all_meta.append(
                            {
                                "doc_id": doc_id,
                                "chunk_id": chunk.chunk_id,
                                "page_number": chunk.page_number,
                                "version": chunk.version,
                                "text": chunk.text,
                                "source_path": str(pdf),
                            }
                        )
                except Exception as exc:  # noqa: BLE001
                    failed_files.append({"file": str(pdf), "error": str(exc)})
                    logger.exception("pdf_ingest_failed", extra={"extra_data": {"file": str(pdf)}})

            indexed_count = 0
            if all_texts:
                embeddings = embedding_service.embed_texts(all_texts)
                indexed_count = self.add(embeddings, all_meta)

            summary = {
                "pdf_count": len(pdf_files),
                "chunk_count": indexed_count,
                "index_path": str(self.index_path),
                "metadata_path": str(self.meta_path),
                "failed_files": failed_files,
            }
            logger.info("vector_store_ingest_complete", extra={"extra_data": summary})
            return summary
