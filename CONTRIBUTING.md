# Contributing

1. Create a focused branch for each change.
2. Keep the frontend framework-free (HTML, CSS and vanilla JavaScript).
3. Keep the backend on FastAPI and SQLite unless an architecture change is discussed first.
4. Preserve the original sibling `hackertube-data` dataset. Never rewrite source JSONL files.
5. Add or update tests for API behaviour and security-sensitive changes.
6. Run:
   ```bash
   node --check static/app.js
   python -m compileall -q app scripts tests
   pytest -q
   ```
7. Do not commit local databases, model weights, credentials, virtual environments or browser data.

Keep changes local until the maintainer explicitly requests a push or deployment.
