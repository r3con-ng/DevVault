# DevVault

> Discover ideas. Build knowledge. Keep learning.

DevVault is an independent, community-curated video discovery and learning platform for developers and curious learners. It brings together technical talks, lectures, explainers and educational videos with community recommendation signals, topic discovery and lightweight learning tools.

Inspired by the Hacker News ecosystem and the publicly available HackerTube catalogue, DevVault is a separate project with its own implementation and visual identity. It is not affiliated with HackerTube, YouTube, Google, Hacker News or Y Combinator.

## Highlights

- **Community-led discovery:** explore a curated catalogue using Hacker News recommendation and discussion signals.
- **Daily Mix:** a date-seeded selection designed to balance relevance with topic and channel diversity.
- **Search:** SQLite FTS5 search with optional local semantic retrieval.
- **Personalised recommendations:** local recommendations based on saved and watched videos.
- **Learning paths:** curated collections with progress tracking.
- **Personal library:** likes, Watch Later, watched status and viewing history.
- **Study workspace:** browser-local notes and user-supplied timestamped transcript chapters.
- **Local-first privacy:** no account, hosted inference API or cross-device synchronisation is required.

## Interface

DevVault uses a multi-page HTML interface. Each major destination has its own URL and HTML document, with shared navigation, search, theme controls and visual components.

| Destination | Route |
|---|---|
| Home | `/` |
| Browse and search | `/browse` |
| Daily Mix | `/daily` |
| For You | `/for-you` |
| Evergreen | `/evergreen` |
| Categories | `/categories` |
| Liked videos | `/liked` |
| Viewing history | `/history` |
| Watched videos | `/watched` |
| Watch Later | `/later` |
| Learning paths | `/playlists` |
| Learning progress | `/progress` |
| Video details | `/watch/{video-id}` |
| Settings | `/settings` |
| About | `/about` |

## Technology

| Layer | Technology |
|---|---|
| Frontend | Semantic HTML, CSS, vanilla JavaScript |
| API | Python and FastAPI |
| Catalogue | SQLite and FTS5 |
| Optional semantic retrieval | FastEmbed and ONNX Runtime on CPU |
| Tests | pytest and FastAPI TestClient |

The core application does not require a hosted AI service, paid inference API, PyTorch or CUDA.

## Requirements

- Python 3.11 or later
- Node.js (for JavaScript syntax checks)
- The source catalogue files in a local data directory
- Optional: a YouTube Data API v3 key for duration metadata enrichment
- Optional: yt-dlp for public video availability checks

## Installation

The source catalogue is maintained separately from the application repository. Place the catalogue directory alongside the project, or set `DEVVAULT_DATA_DIR` to its location.

```bash
git clone https://github.com/r3con-ng/DevVault.git
cd DevVault

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python scripts/import_data.py
uvicorn app.main:app --host 127.0.0.1 --port 8765 --reload
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765).

The importer generates `data/devvault.db`. Source JSONL files are read-only inputs and are not modified. The catalogue and generated database are not included in this repository.

## Optional semantic search

Keyword search is available by default. To enable local semantic query encoding:

```bash
pip install -r requirements-ml.txt
python scripts/setup_semantic_search.py
```

The default encoder is BAAI/bge-small-en-v1.5 and runs through ONNX Runtime on CPU. Model files are cached locally. The selected encoder must be compatible with the embedding space used by the catalogue vectors.

## Optional duration metadata

YouTube duration metadata is not included in the source catalogue. To enrich a local installation:

1. Enable YouTube Data API v3 in Google Cloud Console.
2. Create an API key restricted to YouTube Data API v3.
3. Keep the key in an environment variable; do not add it to source files.

```bash
export YOUTUBE_API_KEY="your-restricted-key"
python scripts/fetch_durations.py
python scripts/import_data.py
```

The fetcher writes a resumable local cache to `data/durations.json`. Use `--limit 50` for a small test or `--refresh` to refresh cached records. The cache is excluded from version control. API quota and YouTube developer policies apply.

## Optional full-catalogue availability check

To inspect whether catalogue videos are currently discoverable through YouTube, install yt-dlp and run the rate-limited checker:

```bash
pip install yt-dlp
python scripts/check_availability.py
```

The checker queries the multi-video watch page in batches of up to 50 IDs and performs individual metadata checks for IDs omitted from a batch. It does not download video media. Results are checkpointed to `data/youtube_availability.json`, which is excluded from Git; rerunning the command resumes from the last completed IDs. Use `--refresh` to recheck every ID, `--limit 50` for a small test, or `--sleep 2` to increase the delay between batch requests.

Availability is a point-in-time observation. An accessible result means the unauthenticated watch page returned the video; the checker does not distinguish public from unlisted visibility or verify embed permissions. Regional restrictions, age settings, account requirements and future removals can affect playback differently from catalogue discoverability. This check is not a substitute for an end-user playback test.

## Privacy and data handling

- Personal library data, notes and user-supplied transcripts are stored in browser `localStorage`.
- Personal data is not sent to a DevVault account or synchronised to a server.
- The optional duration and availability caches and generated database remain local and are excluded from Git.
- Video playback and thumbnails are served by YouTube and may contact YouTube domains.
- The development server binds to localhost by default. Public hosting requires a separate security review.

## Dataset attribution and licensing

The catalogue is based on the separate HackerTube open dataset, released under the [Open Data Commons Attribution License (ODC-By) v1.0](https://opendatacommons.org/licenses/by/1-0/), and derived from [open-index/hacker-news](https://huggingface.co/datasets/open-index/hacker-news). Redistributions and derivative catalogue uses must preserve the applicable attribution.

Please credit [HackerTube](https://hackertube.org/) and the upstream dataset. Hacker News is provided by Y Combinator; comments remain the work of their authors. Video titles, thumbnails and channel names belong to their respective creators.

The DevVault application code is licensed under the [MIT License](LICENSE). The external catalogue is not included in this repository and remains subject to its own licence and attribution requirements.

## Development

```bash
node --check static/multipage.js
python -m compileall -q app scripts tests
python scripts/audit_catalogue.py
pytest -q
git diff --check
```

See the [architecture](docs/ARCHITECTURE.md), [frontend structure](docs/FRONTEND_STRUCTURE.md), [accessibility and availability review](docs/ACCESSIBILITY_AND_AVAILABILITY_QA.md), [release checklist](docs/RELEASE_CHECKLIST.md), [contribution guide](CONTRIBUTING.md) and [security policy](SECURITY.md).

## Project status

DevVault is under active development. Authentication, cloud synchronisation, automatic transcript acquisition and public multi-user hosting are not part of the current release scope. See the [changelog](CHANGELOG.md) and [release checklist](docs/RELEASE_CHECKLIST.md) for verification status.
