# Contributing to SevaAI

Thank you for your interest in contributing to SevaAI!

## Development Workflow
1. Fork and clone the repository.
2. Run `.\sevaai\setup_sevaai.ps1 -InstallOnly` (Windows) or install `sevaai/backend/requirements-dev.txt` in a Python 3.11+ virtual environment.
3. Never commit `.env`, `.venv/`, `*.db`, or real API keys.
4. Run `pytest -v` in `sevaai/backend/` before opening a pull request.
5. Follow Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
