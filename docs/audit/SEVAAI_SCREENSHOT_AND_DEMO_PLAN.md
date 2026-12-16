# SevaAI — Screenshot and Live Demonstration Plan

**Important:** No screenshots were fabricated during this audit. Below is the exact readiness assessment of all 10 target portfolio screenshots and the prerequisite work required before each can be legitimately captured.

| # | Target Screenshot / Demo Workflow | Current Readiness | What Exists Today | Required Work Before Capture |
|---|---|---|---|---|
| **1** | **SevaAI Landing Page** | **PARTIAL** | `sevaai/frontend/index.html` + `styles.css` render hero, search bar, and 3 category cards. | Remove or implement non-functional `#voiceBtn` and `#schemeFile` prototype buttons; show auth state in header. |
| **2** | **User Registration & Login** | **BROKEN** | `login.html` & `register.html` render forms. | Fix "Mobile number" label/input to Email (Package 06) and fix `auth.py` case-sensitivity (Package 01). |
| **3** | **Government Document Upload** | **MISSING** | No upload UI or `/documents/upload` endpoint exists. | Build admin upload endpoint (Package 03) and upload UI form with gov metadata fields (Package 06). |
| **4** | **Document Processing Status** | **MISSING** | No `Document` DB model, background job, or status UI. | Add `Document` status tracking (`processing` / `indexed` / `failed`) and status table in UI (Packages 02, 03, 06). |
| **5** | **Document Library** | **MISSING** | No `GET /documents` endpoint or library view. | Implement `GET /api/v1/documents` and render searchable/filterable document cards (Packages 03, 06). |
| **6** | **AI Question / Chat Interface** | **BROKEN** | `index.html` search bar exists, but `script.js` discards output on `index.html` and `/ask` crashes with `UnboundLocalError`. | Fix `pipeline.py` `latency_ms` bug (Package 01), fix `target_language` payload, and render answer panel on `index.html` (Package 06). |
| **7** | **Grounded Answer with Citations** | **BROKEN** | Backend `AskResponse` returns `answer` + `sources`, but `pipeline.py` crashes and `script.js` discards `overview` & `sources`. | Fix `pipeline.py` (Package 01) and render `overview`, `eligibility`, `documents`, `next_steps`, and source badges (Package 06). |
| **8** | **Source Document / Page Reference** | **MISSING** | `sources` contains `doc_id`, `page_number`, `score`, `text`, but UI never displays it. | Render expandable/clickable citation cards showing document title, page number, similarity score, and retrieved excerpt (Package 06). |
| **9** | **Admin Document Management** | **MISSING** | No admin role, no delete endpoint, no admin UI. | Add `admin` role + `DELETE /documents/{id}` + admin management view (Packages 03, 06). |
| **10** | **Responsive / Mobile Interface** | **PARTIAL** | `styles.css` includes layout rules, but interactive workflows are broken. | Verify mobile viewport (`390x844`) across all fixed pages after Package 06 completion. |

### Recommended Live Demo Script (Post-MVP Packages 00–07)
1. **Admin Flow:** Sign in as admin → open Document Management → upload an official government PDF with title, authority, and category → show `processing` → `indexed` status.
2. **Citizen Flow:** Sign in as citizen → ask a question in English (and Hindi/Marathi) → show structured answer (`Overview`, `Eligibility`, `Documents`, `Next Steps`) + clickable citations with page numbers.
3. **Safety Fallback Flow:** Ask an out-of-scope question (e.g., "What is the weather today?") → show strict abstention fallback without hallucination.
