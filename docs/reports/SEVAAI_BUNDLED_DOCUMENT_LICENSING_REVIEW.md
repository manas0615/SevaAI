# SevaAI — Bundled Government Document Technical Rights Review

**Date:** 2026-12-16
**Scope:** Technical rights review of the 4 local sample PDFs under `sevaai/backend/data/pdfs/` *(not legal advice)*.
**MIT License Boundary:** The root MIT `LICENSE` applies **only** to SevaAI's original source code and project-owned documentation; it does **not** grant rights to third-party or government PDFs.

## Official Policy References Evaluated
- **PIB Copyright Policy:** `https://www.pib.gov.in/content/102_2_Copyright-Policy.aspx` (permits reproduction of PIB-featured material free of charge with attribution, provided it is accurate and not derogatory, while **excluding** third-party copyright material).
- **Open Government Data / NDSAP & GODL:** `https://data.gov.in/policies` (applies to datasets published under Government Open Data License - India).
- **Guidelines for Indian Government Websites (GIGW):** `https://guidelines.india.gov.in/guidelines/` (portal content remains departmental property unless an explicit policy permits reuse; third-party assets and state emblems are excluded).

---

## Per-Document Assessment

### 1. `health.pdf` (27 pages)
- **Title & Authority:** *Ayushman Bharat Pradhan Mantri Jan Arogya Yojana — Beneficiary Empowerment Guidebook* (March 2019), National Health Authority (NHA), Government of India.
- **Canonical Portal Reference:** `https://www.pmjay.gov.in/` / `https://mera.pmjay.gov.in/` / `https://cgrms.pmjay.gov.in/`
- **Internal Copyright / License Statement:** None found inside the 27-page PDF.
- **Assessment:**
  - Linking to original portal: **Supported**
  - Internal processing / indexing: **Supported** (for authorized local/private deployment)
  - Quoting limited passages with attribution: **Conditional** (subject to NHA/GIGW portal terms)
  - Republishing complete PDF in public Git: **Unverified** — no explicit redistribution license in PDF
- **Final Status:** **Unverified** (excluded from public Git; preserved locally).

### 2. `natonal food security.pdf` (251 pages)
- **Title & Authority:** *Re-vamped National Food Security Mission (NFSM) Operational Guidelines (2018-19 to 2019-20)*, Department of Agriculture, Cooperation and Farmers Welfare, Ministry of Agriculture and Farmers Welfare, Government of India.
- **Canonical Portal Reference:** Ministry of Agriculture & Farmers Welfare (`agricoop.gov.in` / `nfsm.gov.in`).
- **Internal Copyright / License Statement:** None found across 251 pages.
- **Assessment:**
  - Linking to original portal: **Supported**
  - Internal processing / indexing: **Supported** (for authorized local/private deployment)
  - Quoting limited passages with attribution: **Conditional** (subject to departmental copyright policy)
  - Republishing complete PDF in public Git: **Unverified** — no explicit redistribution license in PDF
- **Final Status:** **Unverified** (excluded from public Git; preserved locally).

### 3. `scheme.pdf` (4 pages)
- **Title & Authority:** *RU-39-02-0186-210922/FACTSHEET: 'myScheme Platform'* (September 21, 2022), Ministry of Electronics & Information Technology (MeitY) / NeGD.
- **Canonical Portal Reference:** `https://www.myscheme.gov.in/` and `https://pib.gov.in/PressReleaseIframePage.aspx?PRID=1839175`
- **Internal Copyright / License Statement:** None found inside the 4-page PDF; cites PIB press release and `myscheme.gov.in` screenshots/diagrams.
- **Assessment:**
  - Linking to original portal: **Supported**
  - Internal processing / indexing: **Supported**
  - Quoting limited passages with attribution: **Conditional** (PIB policy permits reproduction of PIB-featured material with attribution, excluding third-party material)
  - Republishing complete PDF in public Git: **Unverified** — PDF contains embedded portal screenshots/graphics and lacks an explicit standalone redistribution grant
- **Final Status:** **Unverified** (excluded from public Git; preserved locally).

### 4. `students schlorship.pdf` (7 pages)
- **Title & Authority:** *Guidelines: Central Sector Scheme of Scholarship for College and University Students*, Ministry of Human Resource Development (now Ministry of Education), Department of Higher Education (Scholarship Bureau), Government of India.
- **Canonical Portal Reference:** `https://scholarships.gov.in/`
- **Internal Copyright / License Statement:** None found across 7 pages.
- **Assessment:**
  - Linking to original portal: **Supported**
  - Internal processing / indexing: **Supported**
  - Quoting limited passages with attribution: **Conditional** (subject to Ministry of Education / NSP copyright policy)
  - Republishing complete PDF in public Git: **Unverified** — no explicit redistribution license in PDF
- **Final Status:** **Unverified** (excluded from public Git; preserved locally).

---

## Repository Safeguards
- `.gitignore` excludes `sevaai/backend/data/pdfs/*.pdf`, `*.faiss`, and `metadata.json`.
- Public Git tree contains **0** PDF files; all 4 local PDFs remain intact on disk.
