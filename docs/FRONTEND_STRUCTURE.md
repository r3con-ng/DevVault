# Frontend Structure

DevVault uses a multi-page HTML frontend served by FastAPI. Each destination is a real HTML document with a stable route; shared JavaScript supplies common interactions and page-specific data loading.

## Project layout

```text
DevVault/
├── app/
│   └── main.py
├── static/
│   ├── favicon.svg
│   ├── devvault-mark.svg
│   ├── reference.css
│   ├── multipage.css
│   ├── multipage.js
│   └── pages/
│       ├── index.html
│       ├── browse.html
│       ├── daily.html
│       ├── for-you.html
│       ├── evergreen.html
│       ├── categories.html
│       ├── liked.html
│       ├── history.html
│       ├── later.html
│       ├── watched.html
│       ├── playlists.html
│       ├── progress.html
│       ├── watch.html
│       ├── settings.html
│       └── about.html
├── archive/
│   └── legacy-single-page/
├── docs/
├── scripts/
└── tests/
```

## Route map

| Route | Document | Purpose |
|---|---|---|
| `/` | `index.html` | Home and recommended feed |
| `/browse` | `browse.html` | Search, filters and catalogue |
| `/daily` | `daily.html` | Date-seeded Daily Mix |
| `/for-you` | `for-you.html` | Personalised recommendations |
| `/evergreen` | `evergreen.html` | Evergreen videos |
| `/categories` | `categories.html` | Topic taxonomy |
| `/liked` | `liked.html` | Liked videos |
| `/history` | `history.html` | Recently opened videos |
| `/watched` | `watched.html` | Completed videos |
| `/later` | `later.html` | Watch Later queue |
| `/playlists` | `playlists.html` | Curated learning paths |
| `/progress` | `progress.html` | Learning-path progress |
| `/watch/{video-id}` | `watch.html` | Player, evidence, related videos and study notes |
| `/settings` | `settings.html` | Theme and local-library backup controls |
| `/about` | `about.html` | Project information and attribution |

## Shared components

- `reference.css` contains the base layout and component styling used by the reference-inspired interface.
- `multipage.css` contains DevVault identity, page layouts, responsive refinements and study-workspace styling.
- `multipage.js` provides navigation, search, feed loading, cards, theme persistence, local-library actions, watch details and backup/restore.
- Page documents share consistent header and navigation markup so direct links and refreshes work independently.
- Browse search results use compact horizontal rows; discovery feeds and local libraries use responsive thumbnail grids.
- Personal-library and recommendation views include contextual empty states.

## Browser-local storage

| Key | Purpose |
|---|---|
| `dv-liked` | Liked video identifiers |
| `dv-later` | Watch Later identifiers |
| `dv-history` | Recently opened identifiers |
| `dv-watched` | Completed video identifiers |
| `dv-study-{video-id}` | Notes and user-supplied transcript data |
| `dv-theme` | Light/dark theme preference |

The Settings page exports and imports supported library lists and study data. No account, cloud synchronisation or remote user profile is introduced.

## Visual identity and accessibility

The interface uses a consistent DevVault wordmark and SVG mark, with shared navigation and responsive page layouts. The visual language is inspired by familiar video-discovery patterns while retaining an independent product identity.

Page templates use semantic landmarks, a skip link, descriptive control names and a consistent heading hierarchy. Keyboard focus indicators and reduced-motion preferences are supported. See the [accessibility and availability review](ACCESSIBILITY_AND_AVAILABILITY_QA.md) for the scope and limitations of verification.
