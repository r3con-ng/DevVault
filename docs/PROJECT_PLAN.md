# Product Roadmap

## Product overview

DevVault is an independent, community-curated video discovery and learning platform. It helps developers and curious learners find worthwhile talks, understand recommendation context and turn discovery into structured learning.

## Product principles

1. **Useful signal:** prioritise community recommendation evidence and relevance over engagement-driven feeds.
2. **Discovery diversity:** balance strong recommendations with variety across topics and channels.
3. **Explainability:** make available community signals and recommendation context visible.
4. **Local-first privacy:** keep personal collections and study notes in the browser by default.
5. **Free-first architecture:** avoid paid inference and hosted AI dependencies in core workflows.
6. **Data provenance:** document source, licence, attribution and known limitations.

## Current capabilities

- FastAPI service and vanilla HTML/CSS/JavaScript multi-page frontend.
- SQLite catalogue with FTS5 full-text search.
- Imported catalogue of 6,454 videos, 39,834 Hacker News mentions and 27,155 related-video edges.
- Supplied 384-dimensional catalogue embeddings and optional local semantic query encoding.
- Date-seeded Daily Mix with community-score weighting and topic/category/channel diversity.
- Personalised recommendations, topic browsing and evergreen discovery.
- Browser-local likes, Watch Later, watched state, history, notes and user-provided transcript chapters.
- Six curated learning paths with progress tracking.
- Optional duration metadata ingestion and a resumable availability checker.
- Automated API, page and catalogue-integrity tests.

## Roadmap

### Product reliability
- [x] Establish independent DevVault identity and application namespace.
- [x] Import the source catalogue into a generated local database.
- [x] Add deterministic Daily Mix ranking and regression tests.
- [x] Add catalogue-integrity validation.
- [x] Add optional duration metadata ingestion.
- [x] Add a resumable, rate-limited YouTube availability checker.
- [ ] Complete human listening sign-off for Orca speech output.
- [x] Complete and review the full-catalogue availability refresh (6,454 of 6,454 IDs classified).
- [x] Scan visible text contrast across all 15 routes in light and dark themes; correct the dark-theme CTA foreground.
- [x] Review shared hover/active foreground tokens and focus-indicator contrast.
- [ ] Review complex image overlays and third-party embedded controls if those surfaces are changed.

### Discovery and navigation
- [x] Implement separate Home, Browse, Daily Mix, For You, Evergreen, Categories, Library, Learning Paths, Progress, Settings, About and Watch pages.
- [x] Add shared navigation, search, filters and responsive video cards.
- [x] Preserve browser-local library data across the multi-page interface.
- [x] Add library export and import.
- [x] Add dedicated empty states and search-result rows.
- [x] Improve mobile navigation focus handling and keyboard dismissal.
- [ ] Refine discovery explanations and source provenance presentation.

### Learning workspace
- [x] Add learning paths and completion tracking.
- [x] Add local study notes and user-supplied timestamped transcript chapters.
- [ ] Improve study-session workflows and revisitability.
- [ ] Improve progress summaries across learning paths.

### Future opportunities
- Evaluate account synchronisation only with a documented privacy and security model.
- Consider community submissions only with moderation, provenance and licence checks.
- Consider public hosting only after authentication, abuse controls, monitoring and an independent security review.
- Keep future AI enrichment optional and compatible with free or local inference.

## Engineering constraints

- Treat the source catalogue as read-only.
- Keep API keys in environment variables.
- Exclude local databases, metadata caches, credentials and model files from version control.
- Keep personal browser data local unless a future synchronisation design is reviewed.
- Retain a localhost-first development configuration.
- Preserve the independent DevVault identity and applicable dataset attribution.

## Release acceptance criteria

- Clean-checkout installation follows the published setup guide.
- Core discovery, search, Daily Mix, categories, learning paths and local library routes work.
- Automated tests, catalogue audit and static checks pass.
- Responsive layouts and keyboard interactions are verified.
- Accessibility and contrast findings are documented with clear limits.
- External availability status is recorded with timestamp, method and coverage.
- Licensing, security and attribution documentation is complete.
