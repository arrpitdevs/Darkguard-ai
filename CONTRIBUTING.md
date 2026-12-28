# Contributing to DarkGuard AI

Thank you for helping make the web more transparent and user-respecting!

## Development Setup

```bash
git clone https://github.com/<your-username>/darkguard-ai.git
cd darkguard-ai
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

## Adding a New Dark Pattern Rule

1. Verify whether the category already exists in `backend/taxonomy.py`.
2. Add weighted regex patterns or DOM checks in `backend/detector.py` or `backend/html_parser.py`.
3. Include a clear **explanation**, **severity**, and **ethical rewrite suggestion**.
4. Add unit tests covering both **true positives** (manipulative copy) and **false-positive guards** (legitimate UX copy) in `tests/`.
5. Run `pytest` and `ruff check backend tests run.py` before opening a PR.

## Code of Conduct

Be respectful, constructive, and focused on ethical UX engineering. When submitting sample screenshots or snippets, redact any personal or private user data.
