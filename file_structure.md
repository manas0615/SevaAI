# SEVAAI – FILE STRUCTURE (AWS PRODUCTION ARCHITECTURE)

This document defines the complete file and folder structure for the SevaAI system.

Architecture Target:
- Frontend → AWS Amplify
- Backend → FastAPI (Dockerized)
- Deployment → AWS ECS Fargate
- Vector Database → AWS OpenSearch (KNN enabled)
- File Storage → AWS S3 (Official PDFs only)

---

# 1. ROOT STRUCTURE

sevaai/
│
├── frontend/
├── backend/
├── infrastructure/
├── docs/
└── README.md

---

# 2. FRONTEND STRUCTURE (Static – Amplify Hosted)

frontend/
│
├── index.html
├── login.html
├── register.html
├── scheme-details.html
├── styles.css
├── script.js
│
└── config.js        # API base URL configuration

Notes:
- No server-side rendering.
- All backend communication via REST API.
- Base API URL must be configurable for dev/prod.
- CORS must be enabled in backend.

---

# 3. BACKEND STRUCTURE (FastAPI – ECS Deployable)

backend/
│
├── app/
│   │
│   ├── main.py                  # FastAPI entry point
│   │
│   ├── api/
│   │   ├── ask.py               # /api/ask endpoint
│   │   ├── auth.py              # /api/auth endpoints
│   │   ├── schemes.py           # /api/schemes endpoints
│   │   └── health.py            # /health endpoint
│   │
│   ├── core/
│   │   ├── config.py            # Environment config loader
│   │   ├── security.py          # JWT handling
│   │   ├── logging.py           # Structured logging
│   │   └── middleware.py        # CORS, request logging
│   │
│   ├── rag/
│   │   ├── pipeline.py          # Main RAG orchestration
│   │   ├── retriever.py         # OpenSearch KNN search
│   │   ├── embeddings.py        # Embedding generator
│   │   ├── prompt.py            # Strict prompt templates
│   │   └── safety.py            # No-Guess enforcement
│   │
│   ├── services/
│   │   ├── s3_service.py        # PDF ingestion
│   │   ├── opensearch_service.py
│   │   └── translation_service.py
│   │
│   ├── models/
│   │   ├── schemas.py           # Pydantic request/response models
│   │   └── db_models.py         # SQLAlchemy models
│   │
│   ├── db/
│   │   ├── database.py          # DB connection
│   │   └── migrations/
│   │
│   └── utils/
│       ├── chunking.py
│       └── validators.py
│
├── Dockerfile
├── requirements.txt
└── .env.example

---

# 4. INFRASTRUCTURE STRUCTURE (AWS CONFIG)

infrastructure/
│
├── ecs-task-definition.json
├── ecr-build-push.sh
├── opensearch-index-config.json
├── s3-bucket-policy.json
└── deployment-guide.md

---

# 5. DOCS STRUCTURE

docs/
│
├── PROJECT_OVERVIEW.md
├── BACKEND_ARCHITECTURE.md
├── RAG_PIPELINE.md
├── API_SPEC.md
├── SECURITY_AND_SAFETY.md
├── DEPLOYMENT_GUIDE.md
└── TASK_BREAKDOWN.md

---

# 6. ENVIRONMENT VARIABLES (MANDATORY)

The backend must rely ONLY on environment variables.

Required:

APP_ENV=production
SECRET_KEY=
JWT_ALGORITHM=HS256

AWS_REGION=
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=

S3_BUCKET_NAME=

OPENSEARCH_HOST=
OPENSEARCH_PORT=
OPENSEARCH_USERNAME=
OPENSEARCH_PASSWORD=
OPENSEARCH_INDEX=sevaai-index

EMBEDDING_MODEL=
LLM_MODEL=

SIMILARITY_THRESHOLD=0.75
TOP_K=5

---

# 7. DOCKER REQUIREMENTS

Docker container must:

- Expose port 8000
- Run via Uvicorn
- Use production config
- Be ECS Fargate compatible
- Not store local vector files
- Connect externally to OpenSearch

---

# 8. OPENSEARCH REQUIREMENTS

OpenSearch index must:

- Enable KNN
- Use dense_vector field
- Store:
    - chunk_id
    - scheme_name
    - text_chunk
    - source_pdf
    - page_number
    - embedding_vector

---

# 9. NON-NEGOTIABLE RULES

- No local FAISS usage
- No in-memory vector DB
- No hallucination allowed
- Strict schema response only
- Every answer must include source reference
- If similarity < threshold → return safety fallback

---

END OF FILE_STRUCTURE