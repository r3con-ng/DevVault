# Release Checklist

This checklist records the technical, accessibility, data, security and documentation work required before a public release.

## Application and functionality

- [x] Multi-page HTML, CSS and vanilla JavaScript interface.
- [x] FastAPI API and SQLite/FTS5 catalogue.
- [x] Local recommendations and catalogue-vector similarity.
- [x] Optional local hybrid search using FastEmbed and ONNX Runtime.
- [x] Local library, learning paths and study workspace.
- [x] Security headers and HTTPS-only external Hacker News links.
- [x] Isolated API test fixtures and GitHub Actions workflow.
- [x] Setup, architecture, frontend, security and contribution documentation.

## Accessibility and visual quality

- [x] Inspect browser accessibility trees for landmarks, heading hierarchy, names and interactive controls.
- [x] Add skip-to-content links and keyboard-visible focus indicators.
- [x] Verify mobile navigation focus entry, dismissal and focus restoration.
- [x] Run Orca 51.2 with eSpeak NG and inspect spoken-output traces on Home and Browse.
- [x] Hide decorative navigation glyphs from assistive technology and align search naming.
- [x] Review primary text and accent-token contrast on light and dark surfaces.
- [x] Scan 1,606 visible text elements per theme across all 15 routes; correct the dark-theme CTA contrast failure.
- [ ] Obtain human listening sign-off for speech pronunciation and intelligibility.
- [x] Review shared hover/active foreground tokens and focus-indicator contrast.
- [ ] Review complex image overlays and third-party embedded controls if those surfaces are changed.

## External data verification

- [x] Perform an initial stratified live availability sample across the catalogue ranking distribution.
- [x] Add a resumable, rate-limited checker with batched lookups and individual follow-up checks.
- [x] Complete the full 6,454-ID availability refresh and review unresolved/error classifications: 6,409 accessible, 38 unavailable, 7 region-restricted, 0 unresolved errors.
- [ ] Review source attribution and redistribution requirements before including external data in a release.

## Repository readiness

- [x] Include the MIT licence for original application code.
- [ ] Review repository contents for credentials, local paths, personal data and generated artifacts.
- [ ] Capture current desktop and mobile screenshots.
- [ ] Confirm the source dataset licence and required attribution for any redistributed derivative.
- [ ] Review dependency versions and automated workflow results.
- [ ] Confirm repository visibility and release versioning.
- [ ] Publish only after the release review is complete.

A passing automated test suite does not by itself constitute a complete accessibility, security or external-content review.
