# SevaAI — 3-Minute Demonstration Script & Recording Checklist

**Target Duration:** ~3 minutes  
**Recording Destination:** `docs/assets/video/` *(no video recorded yet)*

---

## 3-Minute Walkthrough Sequence

1. **Introduction & Problem (0:00–0:20)**
   - Introduce SevaAI as a document-grounded GovTech assistant for government scheme information.
   - Explain the problem: eligibility rules and required documents are scattered across long PDFs, and ungrounded chatbots risk hallucinating requirements.
2. **Authentication Experience (0:20–0:40)**
   - Open `login.html` / `register.html` showing the centered 420px card, password visibility toggle, and inline validation. Sign in as an administrator.
3. **Document Library & Admin Upload (0:40–1:15)**
   - Open `documents.html`, then switch to `admin.html`.
   - Upload a **synthetic or permitted** sample government PDF with issuing authority, category, and official URL.
   - Show the background job transition from `pending`/`processing` to `indexed` with page and chunk counts.
4. **Grounded Question Answering & Citations (1:15–1:55)**
   - Return to `index.html`, ask a question covered by the uploaded PDF.
   - Highlight the structured response (`Overview`, `Eligibility`, `Required Documents`, `Application / Next Steps`) and the verified citation card (document title, authority, page number, match score, and excerpt).
5. **Controlled Extractive Fallback Demo (1:55–2:30)**
   - Using an **intentionally simulated development fault** (e.g., invalid/unset provider key in local dev), submit the same question.
   - Show the warning banner, `Extractive Fallback` badge, non-synthesized placeholders, and preserved source excerpts—demonstrating zero hallucination even during an AI outage.
6. **Mobile Responsiveness & Architecture Close (2:30–3:00)**
   - Toggle browser DevTools to `390 × 844` mobile view, open the hamburger navigation menu, and show the stacked responsive layout.
   - Summarize the stack: FastAPI, SQLAlchemy/Alembic, PyMuPDF + Tesseract OCR, SentenceTransformers + FAISS, and Gemini 4 Hydrogen with 4-level fallback.

---

## OBS Studio Recording Checklist
- [ ] Use a synthetic or permitted sample PDF (never private or unlicensed documents).
- [ ] Verify `.env` and API keys are never visible on screen or in terminal windows.
- [ ] Set display resolution to `1920 × 1080` (or `1366 × 768`), 30 fps, crisp browser zoom (100%).
- [ ] Clear browser DevTools console errors and close unrelated tabs.
- [ ] Save final recording under `docs/assets/video/sevaai-demo.mp4` (or `.webm`).
