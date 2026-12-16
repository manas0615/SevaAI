# SEVAAI – STRICT RAG PIPELINE

Core rule: ZERO hallucination.

---

# 1. PDF INGESTION

Source: AWS S3

Steps:
1. Fetch PDF
2. Extract text (PyMuPDF)
3. Clean text
4. Chunk:
   - 500–800 tokens
   - 100 overlap
5. Generate embeddings
6. Store in OpenSearch index

---

# 2. OPENSEARCH INDEX STRUCTURE

Fields:
- chunk_id (keyword)
- scheme_name (keyword)
- text_chunk (text)
- source_pdf (keyword)
- page_number (integer)
- embedding_vector (dense_vector, 1536 dims)

KNN must be enabled.

---

# 3. QUERY FLOW

1. Receive user query
2. Generate embedding
3. KNN search (Top-K)
4. Check similarity threshold
5. If below threshold → safety fallback
6. If above threshold:
    - Combine top chunks
    - Inject into strict prompt
    - Generate structured output

---

# 4. STRICT PROMPT TEMPLATE

The LLM must:

- Only use provided context
- Not assume missing info
- Return structured JSON
- If info missing → return null fields

---

# 5. SAFETY FALLBACK

If:
- similarity < threshold
- no relevant chunks

Return:

{
  "error": "Information not found in official documents."
}

---

# 6. TRANSLATION FLOW

If language != English:

- Generate English response
- Translate each field separately
- Preserve structure
- Preserve source citation

---

END OF RAG_PIPELINE