# Testing & Troubleshooting Guide

## Running Automated Tests
```powershell
cd sevaai\backend
.\.venv\Scripts\python.exe -m pytest -v
```
All tests use `FakeEmbeddingService` and `FakeGeminiService` so CI runs offline with zero API charges.

## Troubleshooting
- **Windows `WinError 4551` on `torch_python.dll`:** Windows Application Control blocks unsigned DLLs inside `.venv\Lib\site-packages\torch\lib\`. Run via Docker (`docker build -t sevaai-backend sevaai/backend`) or Linux CI.
- **Windows `alembic.exe` / `pytest.exe` blocked:** Invoke via `.\.venv\Scripts\python.exe -m alembic` and `.\.venv\Scripts\python.exe -m pytest`.
- **Production startup `ValidationError` on `SECRET_KEY`:** Set a random `SECRET_KEY` of at least 32 characters when `ENVIRONMENT=production`.
- **OCR skipped warning:** Ensure `tesseract` is installed and on `PATH` (included automatically in `sevaai/backend/Dockerfile` and `.github/workflows/ci.yml`).


## Responsive Design & Browser Verification
- **Breakpoints & Strategy:** Fluid `clamp()` typography, `min()`/`max()` sizing, `100dvh`, `env(safe-area-inset-*)`, CSS Grid/Flexbox, `>= 44px` touch targets, and a collapsible mobile navigation menu (`<= 768px`).
- **Verified Viewports (Playwright Chromium):** `360x800`, `375x812`, `390x844`, `393x852`, `412x915`, `768x1024`, `1024x768`, `1366x768`, `1920x1080`, and `844x390` (landscape) across all 7 HTML pages (0 horizontal overflow).
- **Screenshots:** Stored in `docs/assets/screenshots/`.
