# Changelog

Notable changes to DevVault are documented here. Unreleased work is listed separately from versioned development milestones.

## Unreleased

### Accessibility and quality assurance
- Added explicit accessible names to global search fields and skip-to-content links across the multi-page interface.
- Standardised page heading hierarchy and reviewed browser accessibility trees for landmarks, navigation, controls and video actions.
- Refined light- and dark-theme accent colours for improved text contrast.
- Audited 1,606 visible text elements across all 15 routes in both themes; corrected dark-theme CTA text and recorded zero remaining default-state contrast failures.
- Ran Orca 51.2 with eSpeak NG and inspected spoken output for the skip link, page title, navigation, search field, landmarks, controls and filter selector.
- Hid decorative navigation glyphs from assistive technology and aligned the search placeholder with its accessible name.
- Added descriptive accessible names and help-text relationships to video study fields, with polite status feedback for saved notes.
- Added a resumable, rate-limited YouTube availability checker with batched lookups and individual follow-up checks.
- Completed a full live availability refresh for all 6,454 catalogue IDs: 6,409 accessible, 38 unavailable, 7 region-restricted and zero unresolved extractor errors.

### Interface and discovery
- Added dedicated empty states for personal libraries and personalised recommendations.
- Introduced a horizontal result-row layout for Browse search results while retaining responsive video grids elsewhere.
- Improved mobile navigation focus entry, Escape and backdrop dismissal, focus restoration and expanded-state announcements.
- Limited personal-library detail lookups to batches of 12 concurrent requests.
- Added feedback when timestamped transcript chapters are saved.
- Corrected singular and plural video-count labels.

### Catalogue and metadata
- Added a read-only catalogue integrity audit covering video identifiers, metadata, taxonomy, Hacker News references, related-video edges and FTS index consistency.
- Added optional YouTube duration metadata ingestion and a resumable local cache.
- Performed an initial stratified live availability sample; the full-catalogue refresh is documented separately in the QA report.

### Branding and documentation
- Introduced a unified DevVault SVG brand mark for the favicon and shared header across all 15 HTML pages.
- Reworked repository documentation into public-facing project, architecture, contribution, security and release references.

## 1.1.0-dev.1

- Established DevVault as an independent project identity inspired by the Hacker News ecosystem.
- Added a deterministic, date-seeded Daily Mix with weighted community ranking and topic/channel diversity.
- Added optional duration metadata ingestion and length-filter support.
- Moved generated database and semantic model cache naming into the DevVault namespace.
- Expanded API regression coverage for Daily Mix determinism, date changes and duration filtering.

## 1.0.0-rc.1

- Introduced the responsive discovery interface, local collections and theme preference.
- Added personalised recommendations using local library signals, Hacker News relationship edges and catalogue embeddings.
- Added lexical search and optional hybrid retrieval with local query embeddings and reciprocal-rank fusion.
- Added learning paths, progress tracking, study notes and user-supplied timestamped transcript chapters.
- Added security headers, external-link validation and bounded search and pagination inputs.
- Added setup documentation, architecture notes and automated tests.

## Implementation notes

Hybrid search falls back to SQLite FTS5 when the optional local encoder is unavailable. The core application does not use a hosted inference API.
