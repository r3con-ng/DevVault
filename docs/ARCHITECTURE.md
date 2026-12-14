# Architecture

DevVault is a local-first web application with a static multi-page frontend, a FastAPI service and a SQLite catalogue. Optional semantic retrieval runs locally and does not require a hosted inference provider.

## System overview

```mermaid
flowchart TD
  Browser[HTML, CSS and JavaScript] --> API[FastAPI service]
  API --> FTS[SQLite FTS5]
  API --> DB[(SQLite catalogue)]
  API --> Edges[Hacker News relationship graph]
  API --> Vectors[Catalogue embeddings]
  Query[Search query] --> Encoder[Optional local encoder]
  Encoder --> Fusion[Reciprocal-rank fusion]
  FTS --> Fusion
  Vectors --> Fusion
  Fusion --> API
  Browser --> LocalState[Browser localStorage]
```

## Application layers

### Frontend
Each major destination is a separate HTML document. Shared CSS and JavaScript provide navigation, search, theme persistence, video cards, library actions and page-specific data loading.

### API
FastAPI serves the HTML documents, static assets and JSON endpoints. API inputs are bounded and database access uses parameterised queries.

### Catalogue
SQLite stores video metadata, Hacker News recommendation evidence, related-video edges, optional duration fields and the FTS5 search index.

### Semantic retrieval
Supplied catalogue vectors support item similarity. Optional FastEmbed and ONNX Runtime encode search queries locally using a compatible BGE model. Hybrid ranking combines lexical and vector retrieval through reciprocal-rank fusion.

## Data boundaries

- The source catalogue is maintained outside the application repository and imported into a generated SQLite database.
- Importing the catalogue rebuilds the generated database; local changes to that database should be backed up before re-importing.
- Likes, watched IDs, history, Watch Later, notes and user-supplied transcripts remain in browser `localStorage`.
- The optional duration cache is stored locally and excluded from version control.
- No account service, hosted inference endpoint or cross-device sync is required.

## Runtime

The recommended local development bind is `127.0.0.1:8765`. The semantic encoder loads from a local cache; API requests do not download model weights.

## Discovery and metadata

- `/api/daily` uses the local calendar date as a deterministic seed. Weighted community ranking is balanced with topic, category and channel diversity.
- `scripts/fetch_durations.py` optionally retrieves duration and status metadata through YouTube Data API v3 using `YOUTUBE_API_KEY` from the process environment.
- The duration cache is written to `data/durations.json`; the importer maps its values to the database duration fields.
- Source catalogue files are treated as read-only inputs. Local API metadata caches should not be committed or redistributed.
