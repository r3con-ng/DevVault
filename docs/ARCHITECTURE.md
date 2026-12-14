# HackerTube architecture

```mermaid
flowchart TD
  Browser[Vanilla HTML CSS JS] --> API[FastAPI]
  API --> FTS[SQLite FTS5]
  API --> DB[(SQLite catalogue)]
  API --> Edges[HN related-video graph]
  API --> Vectors[Supplied 384D catalogue embeddings]
  Query[Search query] --> LocalEncoder[Optional local Sentence Transformers]
  LocalEncoder --> RRF[Reciprocal-rank fusion]
  FTS --> RRF
  Vectors --> RRF
  RRF --> API
  Browser --> LocalState[Browser localStorage]
```

## Data boundaries

- The catalogue database is generated from the sibling `hackertube-data` source directory.
- Importing the dataset rebuilds the generated SQLite database. Back it up before re-importing.
- Likes, watched IDs, history, Watch Later, study notes and pasted transcripts remain in browser localStorage.
- Existing catalogue vectors power item-to-item similarity. Optional FastEmbed/ONNX Runtime encodes search queries locally using the same BGE model family as the supplied vectors.
- Hybrid ranking uses reciprocal-rank fusion so lexical and cosine scores do not need to share a numeric scale.

## Runtime

FastAPI serves static files and JSON endpoints. The recommended local bind is 127.0.0.1:8765. The optional semantic encoder is loaded from the local model cache only; the API never initiates a model download.
