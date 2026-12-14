# Security policy

HackerTube is designed for local use. The default server binds to 127.0.0.1; do not expose it to an untrusted network without adding authentication, TLS, rate limiting and a deployment-specific security review.

## Reporting

For a vulnerability in this project, contact the repository maintainer privately before public disclosure. Include reproduction steps and the affected version.

## Current safeguards

- SQL values are passed through SQLite parameters; dynamic SQL fragments are selected from fixed allow-lists.
- User-controlled catalogue text is HTML-escaped before being inserted into the interface.
- External Hacker News links are restricted to HTTPS URLs.
- Responses include browser security headers and a restrictive Content Security Policy.
- API query sizes and pagination are bounded.
- No account credentials or server-side user profiles are stored.

## Known boundaries

- Likes, history, Watch Later, notes and transcripts are browser-local data, not authenticated or encrypted cloud records.
- There is no authentication or cross-device sync.
- YouTube playback and thumbnails contact YouTube domains.
- Local model files are optional and are never downloaded during an API request.
