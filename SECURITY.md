# Security Policy

DevVault is designed primarily for local use. The development server binds to `127.0.0.1` by default. A public deployment requires authentication, transport security, rate limiting, operational monitoring and a deployment-specific security review.

## Supported versions

Security fixes are applied to the active development branch. No long-term support guarantees are currently provided.

## Reporting a vulnerability

Please report suspected vulnerabilities privately to the repository maintainer before public disclosure. Include:

- A concise description of the issue and its potential impact.
- Reproduction steps or a proof of concept that does not access other users' data.
- The affected commit, version or component.
- Any suggested mitigation.

Avoid including credentials, private user data or unrelated third-party information in a report.

## Existing safeguards

- SQL values are passed through parameterised SQLite queries; dynamic SQL fragments use fixed allow-lists.
- Catalogue text is escaped before being rendered in the interface.
- External Hacker News links are restricted to HTTPS URLs.
- Responses include browser security headers and a restrictive Content Security Policy.
- API query sizes and pagination inputs are bounded.
- The application does not store account credentials or server-side user profiles.

## Security boundaries

- Likes, history, Watch Later, notes and transcripts are browser-local data. They are not authenticated or encrypted cloud records.
- The current application has no account system or cross-device synchronisation.
- Video playback and thumbnails load content from YouTube domains.
- Optional local model files are not downloaded during API requests.
- The local development configuration is not a hardened public-hosting configuration.

Please do not expose a local instance to an untrusted network without an independent security review and appropriate deployment controls.
