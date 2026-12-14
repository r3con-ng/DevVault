# Contributing

Thank you for considering a contribution to DevVault. Focused changes, clear reproduction steps and reliable tests help keep the project maintainable.

## Development principles

- Keep the frontend framework-free: semantic HTML, CSS and vanilla JavaScript.
- Keep the API on FastAPI and the catalogue on SQLite unless a proposed architecture change includes a clear rationale.
- Preserve the upstream source catalogue. Do not modify source JSONL files as part of routine development.
- Keep personal data, generated databases, model weights, credentials and local caches out of commits.
- Prefer accessible native HTML controls, meaningful labels, visible focus indicators and reduced-motion support.
- Add or update tests for behaviour changes, especially API, security and data-import changes.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

Follow the installation instructions in the README to provide the source catalogue and initialise the local database.

## Validation

Run the relevant checks before submitting a change:

```bash
node --check static/multipage.js
python -m compileall -q app scripts tests
python scripts/audit_catalogue.py
pytest -q
git diff --check
```

For frontend changes, also verify the affected routes at mobile and desktop widths, keyboard navigation, browser-console output and the accessibility tree. Include manual assistive-technology findings when available.

## Pull requests

1. Describe the user-facing problem and the proposed solution.
2. Keep each pull request focused and explain any trade-offs.
3. Include tests and concise screenshots for visual changes where useful.
4. Identify data, privacy, licence or security implications.
5. Update the documentation and changelog when behaviour or setup changes.

Do not include API keys, personal browser data, generated databases, downloaded model files or third-party catalogue exports in a pull request.
