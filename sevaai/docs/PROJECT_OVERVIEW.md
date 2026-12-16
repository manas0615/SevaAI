# SEVAAI – PROJECT OVERVIEW

Project Name: SevaAI  
Domain: GovTech – Public Service Information  
Initial Scope: Scholarships  

---

# 1. PROBLEM STATEMENT

Public service information (scholarships, health schemes, pensions) is scattered,
legally complex, and difficult for citizens to navigate.

Students miss deadlines.
Applications get rejected.
Eligibility confusion is common.

SevaAI solves this by acting as a domain-specific AI assistant
that retrieves answers strictly from verified government documents.

---

# 2. CORE PHILOSOPHY

STRICT RAG ONLY.

No guessing.
No hallucination.
No creative interpretation.

Every answer must:
- Be derived from retrieved official documents.
- Provide structured output.
- Include source reference (PDF name + page number).

If answer cannot be found:
Return safety fallback message.

---

# 3. MVP SCOPE (PHASE 1)

Only scholarships.

Features:
- Ask question about scholarship eligibility
- Structured response:
    - Overview
    - Eligibility
    - Required Documents
    - Next Steps
    - Source Citation
- Multilingual output (EN, HI, MR)
- Authentication (basic JWT)
- OpenSearch vector retrieval
- S3 PDF ingestion pipeline

Not included in MVP:
- Recommendation engine
- AI personalization
- Document upload analysis
- Voice AI
- Multi-scheme expansion

---

# 4. SYSTEM ARCHITECTURE

Frontend:
AWS Amplify (Static)

Backend:
FastAPI (Dockerized)
Deployed via ECS Fargate

Vector Database:
AWS OpenSearch (KNN)

Storage:
AWS S3 (Official PDFs)

---

# 5. RAG FLOW

1. User submits query
2. Backend generates embedding
3. Query OpenSearch via KNN
4. Retrieve Top-K chunks
5. Check similarity threshold
6. If below threshold → safety response
7. If above threshold:
    - Inject context into strict prompt
    - Generate structured output
8. Attach source citation
9. Return JSON response

---

# 6. RESPONSE FORMAT (MANDATORY)

{
  "overview": "...",
  "eligibility": ["..."],
  "documents": ["..."],
  "next_steps": ["..."],
  "source": {
      "pdf_name": "...",
      "page_number": ...
  }
}

No deviations allowed.

---

# 7. SAFETY PROTOCOL

If:
- No relevant context found
- Similarity below threshold
- User asks outside scholarship domain

Return:

{
  "error": "Information not found in official documents."
}

Never fabricate information.

---

# 8. MULTILINGUAL STRATEGY

Primary language: English

Workflow:
1. Generate English structured output.
2. If language != English:
    - Translate each field separately.
    - Preserve structure.
    - Do not modify source citation.

---

# 9. SCALABILITY PLAN

Phase 2:
- Add Health schemes
- Add Pension schemes

Phase 3:
- Add analytics dashboard
- Add recommendation engine

Phase 4:
- Introduce Cognito
- Multi-tenant capability

---

# 10. SUCCESS METRICS

- Zero hallucination rate
- Response time < 3 seconds
- >90% structured completeness
- Accurate source citations

---

# 11. DESIGN PRINCIPLES

- Trust through verification
- Mobile-first simplicity
- Zero-guess AI
- Domain-constrained intelligence
- Cloud-native scalability

---

END OF PROJECT_OVERVIEW