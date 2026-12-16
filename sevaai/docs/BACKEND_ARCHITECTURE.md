# SEVAAI – BACKEND ARCHITECTURE

Framework: FastAPI  
Deployment: Docker → AWS ECS Fargate  
Vector DB: AWS OpenSearch  
Storage: AWS S3  

---

# 1. ENTRY POINT

File: app/main.py

Responsibilities:
- Initialize FastAPI app
- Load environment variables
- Setup CORS
- Register routers
- Setup logging middleware
- Health check endpoint

Must expose:
GET /health

---

# 2. ROUTER STRUCTURE

/api/ask        → ask.py
/api/auth       → auth.py
/api/schemes    → schemes.py

All endpoints must return JSON only.

---

# 3. DEPENDENCY INJECTION

Use FastAPI dependency system for:

- JWT verification
- OpenSearch client
- S3 client
- Config loading

No global singletons.

---

# 4. DATABASE

Use PostgreSQL (RDS recommended later).

Tables:

users
- id
- full_name
- mobile
- email
- password_hash
- preferred_category
- created_at

query_logs
- id
- user_id (nullable)
- query_text
- language
- timestamp
- similarity_score

---

# 5. AUTH SYSTEM

JWT-based authentication.

Flow:
- Register → hash password (bcrypt)
- Login → verify password
- Generate JWT (expiry 7 days)
- Protected endpoints use dependency injection

---

# 6. LOGGING

Structured logging required:
- Log every query
- Log similarity score
- Log retrieval count
- Log fallback triggers

---

# 7. ERROR HANDLING

Standard error format:

{
  "error": "Error message"
}

Never expose stack traces in production.

---

# 8. PERFORMANCE REQUIREMENTS

- Response time target < 3 seconds
- Async endpoints
- Connection pooling enabled
- OpenSearch client reused

---

END OF BACKEND_ARCHITECTURE