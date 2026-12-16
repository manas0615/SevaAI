# SevaAI — Bundled Government Document Licensing Review

**Date:** 2026-12-16  
**Location:** `sevaai/backend/data/pdfs/`

| Filename | Pages | Confirmed Title & Authority | Official Source Reference | Redistribution Status |
|---|---:|---|---|---|
| `health.pdf` | 27 | *Ayushman Bharat Pradhan Mantri Jan Arogya Yojana — Beneficiary Empowerment Guidebook* (March 2019), National Health Authority (NHA), Govt. of India | Cataloged on `pmjay.gov.in` / `nha.gov.in` | **UNVERIFIED — EXCLUDED FROM GIT** |
| `natonal food security.pdf` | 251 | *Re-vamped National Food Security Mission (NFSM) Operational Guidelines (2018-19 to 2019-20)*, Dept. of Agriculture, Cooperation & Farmers Welfare, Govt. of India | Ministry of Agriculture & Farmers Welfare | **UNVERIFIED — EXCLUDED FROM GIT** |
| `scheme.pdf` | 4 | *RU-39-02-0186-210922/FACTSHEET: 'myScheme Platform'* (Sept 21, 2022), Ministry of Electronics & Information Technology (MeitY) / NeGD | `pib.gov.in` / `myscheme.gov.in` | **UNVERIFIED — EXCLUDED FROM GIT** |
| `students schlorship.pdf` | 7 | *Guidelines: Central Sector Scheme of Scholarship for College and University Students*, MHRD Dept. of Higher Education (Scholarship Bureau) | `scholarships.gov.in` / Ministry of Education | **UNVERIFIED — EXCLUDED FROM GIT** |

### Safe Default Applied
None of the four PDFs contain an explicit permissive redistribution license in their metadata or opening pages. Per safe release practice:
1. All local PDFs and the local FAISS index are **preserved on disk** (not deleted).
2. `.gitignore` excludes `sevaai/backend/data/pdfs/*.pdf`, `sevaai/backend/vector_store/faiss_index/*.faiss`, and `sevaai/backend/vector_store/faiss_index/metadata.json` from public Git tracking.
3. Automated tests use synthetic PDFs generated in memory, and `INGESTION_AND_OCR_GUIDE.md` documents how administrators upload permitted documents on a clean install.
