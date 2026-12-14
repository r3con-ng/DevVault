# Changelog

## 1.0.0 — Release candidate

- YouTube-inspired responsive discovery interface with local collections and theme preference.
- Personalised recommendations using local library seeds, HN relationship edges and supplied catalogue embeddings.
- Search API supports lexical search and optional hybrid retrieval with local query embeddings and reciprocal-rank fusion.
- Learning paths, local progress tracking, study notes and user-supplied timestamped transcript chapters.
- Security headers, external-link validation and bounded search/pagination inputs.
- Release documentation, setup guidance and regression tests.

### Notes

Hybrid search automatically falls back to SQLite FTS5 when the optional local encoder is not installed or cached. No hosted inference API is used.
