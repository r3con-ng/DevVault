# HackerTube

A local-first, Hacker News-curated video discovery and learning platform. The frontend is plain HTML, CSS and vanilla JavaScript; the backend is FastAPI with SQLite/FTS5.

## Features

- Community-ranked discovery feed with 6,454 catalogue videos.
- Keyword search with SQLite FTS5 and optional hybrid semantic search.
- Hybrid search uses local query embeddings plus supplied 384-dimensional catalogue embeddings and reciprocal-rank fusion.
- Local personalised recommendations from likes, watched items, Watch Later, HN co-recommendation edges and catalogue vectors.
- Six curated learning paths and per-path completion percentages.
- Video detail workspace with browser-local notes and user-supplied timestamped transcript chapters.
- Local likes, Watch Later, watched status and history.
- Responsive YouTube-inspired interface, topic browsing and persistent light/dark theme.
- Security headers, HTTPS-only external HN links, bounded API inputs and SQL parameterisation.
- Automated API regression tests and GitHub Actions CI.

## Requirements

- Python 3.11+
- Existing sibling dataset folder: `../hackertube-data/`
- Node.js (only for the JavaScript syntax check)
- NumPy (installed by the base requirements; used for vector similarity)

## Run on Garuda Linux / Arch

```bash
cd "/run/media/dark_andr0xy/X-Drive/01_Projects & Development/Hackertube Clone/HackerTube"
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/import_data.py
uvicorn app.main:app --host 127.0.0.1 --port 8765 --reload
```

Open http://127.0.0.1:8765

## Enable true hybrid semantic search (optional)

The default install remains lightweight and uses SQLite FTS5. To enable query-level semantic search, install the optional local encoder and cache its model once:

```bash
source .venv/bin/activate
pip install -r requirements-ml.txt
python scripts/setup_semantic_search.py
```

Restart the server. Search mode defaults to Hybrid and uses FastEmbed with ONNX Runtime on CPU. The default model is BAAI/bge-small-en-v1.5, the same model family used to create the supplied catalogue vectors. The setup script caches the model under `~/.cache/hackertube/fastembed`; API requests only load a verified local cache and never download weights. If the optional dependency/model is missing, the API explicitly reports a keyword fallback. No PyTorch, CUDA, hosted inference or API key is required.

To select a different compatible local model, set `HACKERTUBE_EMBED_MODEL` before starting the server. It must produce 384-dimensional vectors from the same embedding space as the catalogue; a matching dimension alone does not guarantee semantic compatibility.

## Data and privacy

The importer reads the original `../hackertube-data` directory and creates a local SQLite database in `data/hackertube.db`. The source dataset is not modified. Set `HACKERTUBE_DATA_DIR` to override the dataset location.

Likes, Watch Later, watched IDs, history, study notes and pasted transcripts stay in browser localStorage. They are not synced to an account or server. Clearing browser site data removes them.

## Development and tests

```bash
pip install -r requirements-dev.txt
node --check static/app.js
python -m compileall -q app scripts tests
pytest -q
```

See [Architecture](docs/ARCHITECTURE.md), [Security](SECURITY.md), [Contributing](CONTRIBUTING.md) and [Changelog](CHANGELOG.md).

## License

The original HackerTube application code is released under the [MIT License](LICENSE). The external `hackertube-data` dataset is not included and remains subject to its own terms and licensing.

## Scope and release notes

This is a local-first release candidate, not a hosted multi-user service. Authentication, cross-device sync, automatic transcript acquisition and production deployment are not included. Do not expose the development server to an untrusted network without a separate deployment security review. No paid API is required.
