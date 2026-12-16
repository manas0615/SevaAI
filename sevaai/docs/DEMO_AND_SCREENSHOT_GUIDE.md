# SevaAI — Screenshot & Demonstration Video Guide

## Screenshot Storage
Store genuine application screenshots under `docs/assets/screenshots/` (e.g., `01-landing.png` through `12-mobile.png`) after running the backend and frontend locally or on Render/Vercel.

## Target Screens
1. `01-landing.png` — Landing page & AI Assistant (`index.html`)
2. `02-login.png` — User Login (`login.html`)
3. `03-register.png` — User Registration (`register.html`)
4. `04-dashboard.png` — Citizen Dashboard (`dashboard.html`)
5. `05-admin-upload.png` — Admin PDF Upload & Metadata Form (`admin.html`)
6. `06-processing-status.png` — Managed Documents & Status Table (`admin.html`)
7. `07-document-library.png` — Citizen Document Library (`documents.html`)
8. `08-document-provenance.png` — Document Provenance Details (`documents.html`)
9. `09-grounded-answer.png` — Structured AI Answer (`index.html` / `scheme-details.html`)
10. `10-citations.png` — Verified Source & Page Citations
11. `11-abstention.png` — Out-of-Scope Abstention Fallback
12. `12-mobile.png` — Responsive Mobile View (`390x844`)

## Demonstration Video Script (3–4 Minutes)
1. **Intro & Problem (0:00–0:35):** Explain citizen difficulty navigating scattered government schemes and why ungrounded chatbots hallucinate.
2. **Admin Ingestion (0:35–1:25):** Sign in as admin → open `admin.html` → upload an official government PDF with authority, category, and source URL → show `pending` → `indexed` status.
3. **Citizen Question & Citations (1:25–2:30):** Open `index.html` → ask an eligibility question → show structured answer (`Overview`, `Eligibility`, `Documents`, `Next Steps`) + page-numbered citation cards.
4. **Abstention & Safety (2:30–3:05):** Ask an out-of-scope question → show strict fallback without hallucination.
5. **Architecture Summary (3:05–3:45):** Show FastAPI + SQLAlchemy/Alembic + FAISS + PyMuPDF/Tesseract OCR + Gemini + Render/Vercel stack.
