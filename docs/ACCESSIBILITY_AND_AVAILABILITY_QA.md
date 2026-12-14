# Accessibility and External Availability Review

**Review date:** 14 December 2026
**Application:** DevVault
**Scope:** Browser accessibility, spoken screen-reader output, visual contrast and external video availability.

## Browser accessibility inspection

The browser accessibility tree was inspected on the Home and video-detail routes. The review verified exposure of the banner, main navigation, main content and footer landmarks; the global search field's accessible name; names for video-card links and action controls; and a descriptive title on the embedded video player.

All 15 page templates include a skip-to-content link. The link is exposed as the first link in the browser accessibility tree and receives focus on the first Tab keypress. Page titles and section headings were reviewed for a consistent H1/H2 hierarchy.

Keyboard interaction checks covered the mobile navigation toggle, first-link focus on open, Escape and backdrop dismissal, focus restoration, theme-toggle state and video-dialog focus handling.

## Orca spoken-output review

Orca 51.2 (AT-SPI2 2.62.2) was launched in the KDE Wayland session with eSpeak NG 1.52.0 through Speech Dispatcher. The review used Chromium's accessibility-enabled rendering and AT-SPI focus events to inspect actual Orca speech output on the Home and Browse pages.

Observed announcements included:

- The page title and document role.
- The skip-to-content link and transition into browse mode.
- Main-content and main-navigation landmarks.
- Navigation-link names.
- The global search field.
- Toggle names and expanded/pressed state announcements.
- The Browse page title, landmark/heading/form/link summary and sort/filter controls.
- On the video-detail page, the video title, Like/Watch Later/Mark watched toggle buttons, Study notes and Transcript & chapters sections, and their editable fields.

The spoken-output trace exposed decorative Unicode navigation icons in link names. Those icons are now marked `aria-hidden="true"`. The sidebar control's accessible name and control relationship were standardised, and the search placeholder now matches its accessible name. The notes and transcript textareas now have explicit accessible names and descriptions; note-save feedback is exposed as a polite status message.

**Review limitation:** the speech-dispatcher output was verified in Orca's debug trace, but a person listening to the physical speaker output has not signed off on pronunciation, pacing or intelligibility. This report does not claim a human-listened screen-reader certification.

## Contrast review

The primary accent tokens were measured against the main light- and dark-theme surfaces.

| Theme | Accent | Page background | Surface | Raised surface |
|---|---|---:|---:|---:|
| Light | `#a94300` | 6.02:1 | 5.38:1 | 4.78:1 |
| Dark | `#ff965c` | 8.92:1 | 6.95:1 | 4.90:1 |

The listed combinations meet the WCAG AA 4.5:1 threshold for normal text. Core text, muted text and link token combinations also passed the tested surface combinations.

A rendered DOM contrast scan was also run across all 15 routes in both light and dark themes. It evaluated 1,606 visible text-bearing leaf elements per theme, applying a 4.5:1 threshold for normal text and 3:1 for large text. The initial dark-theme scan identified white CTA text on the bright orange accent at 2.15:1. The affected Home and empty-state CTAs now use a dark foreground (`#17100b`) in dark theme, producing an 8.76:1 ratio against the accent surface. The repeat scan reported zero text elements below the applicable threshold in either theme.

The focus-indicator tokens were also checked against primary surfaces: light blue `#065fd4` measures 5.84:1 on white and 5.22:1 on the light surface; dark blue `#3ea6ff` measures 7.40:1 on the dark page and 5.76:1 on the dark surface. These exceed the 3:1 non-text contrast target. The shared hover and active styles retain the same high-contrast foreground tokens against the theme surface tokens. The current interface has no disabled text controls in the audited page flows. Pseudo-elements, complex image/thumbnail overlays, dynamically composited layers and third-party iframe controls remain outside the verified scope.

## Initial live YouTube sample

A stratified sample of 50 video identifiers was checked using yt-dlp metadata extraction without downloading media. The sample was distributed across the catalogue ranking range.

- 50 of 50 identifiers resolved.
- 49 results reported public availability.
- 1 result reported unlisted availability.
- No unavailable/deleted/private result or extractor error occurred in the sample.
- A separate check of the 12 highest-ranked entries also resolved as public.

This sample is not a full-catalogue verification. The YouTube Data API key was not configured at the time of the initial review, so the API-backed duration/status workflow was not run.

## Full-catalogue availability refresh

The resumable checker is available at `scripts/check_availability.py`. It queries the multi-video watch page in batches of up to 50 identifiers, then follows up individually for IDs omitted from a batch. If a mixed batch cannot be parsed, the checker splits it into smaller batches to isolate restricted entries. It does not download video media. Results are checkpointed locally in `data/youtube_availability.json`.

A 10-ID smoke test completed successfully: all 10 identifiers were returned as accessible, with no unavailable, restricted/unresolved or error results. The full-catalogue refresh is running separately. Its final coverage and classifications will be recorded here after completion.

Availability is a point-in-time observation. An accessible result means the unauthenticated watch page returned the video; the checker does not distinguish public from unlisted visibility or verify embedding permissions. Region restrictions, age settings, account requirements and later removals may affect playback differently from catalogue discoverability.

## Automated verification

The preceding application QA run recorded:

- 45 automated tests passed; one non-blocking Starlette/httpx deprecation warning was reported.
- Catalogue audit: 6,454 videos, 39,834 mentions and 27,155 related edges; zero errors and zero warnings.
- All 15 application routes returned HTTP 200.
- JavaScript syntax, Python compilation and Git whitespace checks passed.
- The local health endpoint returned an OK status.

## Remaining review item

- Human listening sign-off for Orca pronunciation, pacing and intelligibility. Orca's speech-dispatcher output and AT-SPI focus events were verified, but a person listening to the physical speaker output has not signed off.

Automated tests and accessibility-tree inspection do not, by themselves, establish full accessibility conformance. Third-party player controls and complex image overlays are also outside the scope of this review.
