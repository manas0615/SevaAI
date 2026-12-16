# SevaAI — Full-History Gitleaks Security Audit Report

**Date:** 2026-12-16
**Tool:** Gitleaks CLI `v8.24.2`
**Repository:** Local `master` (`af9b758`, `a1e18d8`; non-shallow)

## 1. Scan Scope & Commands
- **Full Git History (`--all`):** `gitleaks git . --log-opts="--all" --redact --report-format json --report-path <scratch>/git_history.json -v`
  - Scanned **2 commits** (`396.05 KB`).
- **Current Committed Content (`HEAD` export):** `gitleaks dir <head_export> --redact --report-format json --report-path <scratch>/current_content.json -v`
  - Scanned **`398.46 KB`** (intentionally excluding ignored local `.env`, `.venv/`, `venv/`, `*.db`, and unverified `*.pdf` files).

## 2. Findings & Classifications

| # | Commit | File & Line | Rule ID | Classification | Resolution |
|---|---|---|---|---|---|
| 1 | `a1e18d8` | `.github/workflows/ci.yml:35` | `generic-api-key` | **Test fixture or placeholder** (`ci-test-secret-key-...`) | Exact fingerprint added to `.gitleaksignore` + `# gitleaks:allow` on line |
| 2 | `a1e18d8` | `sevaai/backend/tests/conftest.py:115` | `generic-api-key` | **Test fixture or placeholder** (`test-secret-key-...`) | Exact fingerprint added to `.gitleaksignore` + `# gitleaks:allow` on line |

- **Confirmed Real Secrets in Git History or Tracked Content:** **0**
- **Owner-Reported Rotation:** The owner previously reported rotating the Gemini API key twice; Google AI Studio revocation of the older key has not been independently verified.

## 3. Continuous Protection
- Added [`.github/workflows/gitleaks.yml`](../../.github/workflows/gitleaks.yml) using `actions/checkout@v7` (`fetch-depth: 0`), `gitleaks/gitleaks-action@v3`, `GITHUB_TOKEN`, `GITLEAKS_ENABLE_COMMENTS: "false"`, and least-privilege `permissions: contents: read`.
- Re-verified `gitleaks git . --log-opts="--all" --redact` passes with **0 leaks found** (`GIT_EXIT=0`).
