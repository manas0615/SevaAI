# SevaAI Documentation Hub

Welcome to the SevaAI documentation, organized following the [Diátaxis](https://diataxis.fr/) framework.

## Tutorials
- [Quickstart & First Grounded Question](../README.md#installation-and-quickstart) — Guided local setup, database migration, admin creation, and first query.

## How-to Guides
- [Government Document Ingestion & OCR Guide](../sevaai/docs/INGESTION_AND_OCR_GUIDE.md) — Upload PDFs, import allowlisted `.gov.in` / `.nic.in` URLs, configure Tesseract OCR, and set up a clean-install corpus.
- [Testing & Troubleshooting Guide](../sevaai/docs/TESTING_AND_TROUBLESHOOTING.md) — Run `pytest`, Playwright browser checks, and resolve common Windows/Linux issues.
- [Live Gemini 4 Hydrogen Verification Guide](../sevaai/docs/LIVE_GEMINI_VERIFICATION_GUIDE.md) — Owner manual verification checklist for live RAG, citations, and extractive fallback.
- [Deployment Guide (Render + Vercel + PostgreSQL)](../sevaai/docs/DEPLOYMENT_GUIDE.md) — Configure Render Blueprint (`render.yaml`), Persistent Disk, and Vercel static hosting *(reference configuration; not yet deployed)*.
- [Demo Video Script & Recording Checklist](DEMO_SCRIPT.md) — Step-by-step 3-minute walkthrough plan.

## Reference
- [Environment Variables Reference](../README.md#environment-variables) — Complete configuration reference from `config.py` and `.env.example`.
- [API Specification (`/api/v1`)](../sevaai/docs/API_SPEC.md) — Auth, Document Management, AI `/ask`, and Health/Readiness endpoints.
- [CLI Reference](../sevaai/backend/app/cli.py) — `python -m app.cli create-admin --email <email> --name "<name>"`.

## Explanation
- [System Architecture & C4 Diagrams](../sevaai/docs/ARCHITECTURE_AND_C4.md) — System Context, Container, Ingestion, RAG Q&A, Reference Deployment, and crash recovery.
- [RAG Pipeline, 4-Level Fallback & Citations](../sevaai/docs/RAG_AND_CITATIONS.md) — Prompt-injection boundaries, failure classification, extractive fallback, and health semantics.
- [Security Policy](../SECURITY.md) — RBAC, upload/SSRF controls, and vulnerability reporting.

## Visuals & Release Reports
- [Screenshot Gallery](SCREENSHOT_GALLERY.md) — Genuine application captures across desktop and mobile viewports.
- [Release & Validation Reports](reports/SEVAAI_RELEASE_READINESS_REPORT.md) — Audit, testing, licensing, and release checklists.
