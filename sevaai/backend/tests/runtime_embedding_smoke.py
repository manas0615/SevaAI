"""Real CPU Embedding + FAISS runtime smoke verification (run on Linux / Docker)."""
import math
import os
import tempfile
import time
from pathlib import Path

from app.core.config import get_settings
from app.rag.embeddings import EmbeddingService
from app.rag.vector_store import FaissVectorStore


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        os.environ["VECTOR_STORE_DIR"] = td
        get_settings.cache_clear()

        t_load_start = time.perf_counter()
        svc = EmbeddingService()
        samples = [
            "Post-Matric Scholarship provides tuition support for eligible students.",
            "पोस्ट मैट्रिक छात्रवृत्ति योजना के लिए आय प्रमाण पत्र आवश्यक है।",
            "मॅट्रिकोत्तर शिष्यवृत्ती योजनेसाठी उत्पन्न प्रमाणपत्र आवश्यक आहे.",
        ]
        vectors = svc.embed_texts(samples)
        load_and_first_ms = int((time.perf_counter() - t_load_start) * 1000)

        assert len(vectors) == 3, f"Expected 3 vectors, got {len(vectors)}"
        for idx, vec in enumerate(vectors):
            assert len(vec) == 384, f"Expected 384 dims, got {len(vec)}"
            assert all(math.isfinite(x) for x in vec), f"Non-finite value in vector {idx}"
            norm = math.sqrt(sum(x * x for x in vec))
            assert abs(norm - 1.0) < 1e-3, f"Expected unit-normalized vector, got norm={norm}"

        t_q = time.perf_counter()
        q_vec = svc.embed_text("scholarship income certificate eligibility")
        infer_ms = int((time.perf_counter() - t_q) * 1000)

        store = FaissVectorStore()
        metas = [
            {"doc_id": f"smoke-{i}", "chunk_id": f"smoke-{i}-c0", "page_number": 1, "text": txt, "source_path": "smoke.pdf"}
            for i, txt in enumerate(samples)
        ]
        added = store.add(vectors, metas)
        assert added == 3

        reloaded = FaissVectorStore()
        assert reloaded.index.ntotal == 3
        hits = reloaded.search(q_vec, top_k=3)
        assert len(hits) == 3
        assert hits[0].doc_id == "smoke-0"

        print(
            f"RUNTIME_EMBEDDING_SMOKE_PASS: model={svc.model_name} dims=384 "
            f"load_plus_batch_ms={load_and_first_ms} query_infer_ms={infer_ms} top_hit={hits[0].doc_id}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
