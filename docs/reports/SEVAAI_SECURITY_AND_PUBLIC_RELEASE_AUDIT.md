# SevaAI — Security and Public Release Audit

**Date:** 2026-12-16

## 1. Secret Scan & Git History
- **Current Working Tree Scan:** `Select-String` across all non-ignored files found **0** exposed Google API keys, OpenAI-style keys, or private keys in candidate tracked files.
- **`.gitignore` Verification:** `sevaai/backend/.env`, `sevaai/backend/.venv/`, `sevaai/backend/venv/`, and `*.db` are excluded.
- **Git History:** Branch `master` has **0 commits** yet (no historical secrets in Git history).
- **Owner Action Required:** Manually revoke/rotate the Gemini API key previously exposed in `run_backend.txt` (now deleted) and verify the key in `sevaai/backend/.env` is fresh before use.

## 2. Application Security Findings
- **Authentication & RBAC:** `bcrypt` password hashing, HS256 JWTs, case-insensitive email normalization, and `require_admin` enforcement on all document mutation endpoints (**PASS**).
- **Upload & SSRF:** 20 MB limit, MIME + `%PDF-` magic-byte check, SHA-256 deduplication, allowlisted `.gov.in`/`.nic.in` domains, private/loopback/link-local IP blocking, and non-following redirect validation (**PASS**). *Residual note:* DNS-rebinding TOCTOU between `getaddrinfo` and `httpx` connect is a known limitation for single-node MVP.
- **Prompt Injection & Citations:** System instructions separated from `<untrusted_document_context>`, strict JSON parsing, and retrieved chunk-ID verification (**PASS**).

## 3. Bundled PDF Licensing Review (`sevaai/backend/data/pdfs/`)
| Filename | Pages | Identified Document & Authority | License / Redistribution Status |
|---|---:|---|---|
| `health.pdf` | 27 | Ayushman Bharat PM-JAY Beneficiary Empowerment Guidebook (March 2019) | **UNVERIFIED** — No redistribution license in file metadata or page 1 |
| `natonal food security.pdf` | 251 | Re-vamped NFSM Operational Guidelines (2018-19 to 2019-20), Ministry of Agriculture & Farmers Welfare | **UNVERIFIED** — No redistribution license in file metadata or page 1 |
| `scheme.pdf` | 4 | myScheme Platform Factsheet (MeitY, Sept 21, 2022) | **UNVERIFIED** — No redistribution license in file metadata or page 1 |
| `students schlorship.pdf` | 7 | Central Sector Scheme of Scholarship Guidelines, MHRD Dept. of Higher Education | **UNVERIFIED** — No redistribution license in file metadata or page 1 |

**Recommendation:** Owner must either confirm public-domain/open-gov redistribution rights with attribution or remove these 4 PDFs from the public repository before pushing.

## 4. Repository License Status
- No `LICENSE` file exists. A public GitHub repository without an explicit license does **not** grant reuse rights. **Owner must choose and add a license** (e.g., MIT or Apache-2.0) before public release.
