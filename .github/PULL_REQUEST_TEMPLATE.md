## Summary

Describe the purpose and user-facing impact of this change.

## Changes

-
-

## Verification

- [ ] `node --check static/multipage.js`
- [ ] `python -m compileall -q app scripts tests`
- [ ] `python scripts/audit_catalogue.py`
- [ ] `pytest -q`
- [ ] `git diff --check`
- [ ] Relevant routes checked at desktop and mobile widths.
- [ ] Keyboard and accessibility behaviour reviewed for UI changes.

## Data, privacy and security

- [ ] Original source catalogue files were not modified.
- [ ] No credentials, local databases, model weights or browser data were added.
- [ ] External URLs and user-controlled content were reviewed.
- [ ] Documentation and changelog were updated where appropriate.

## Screenshots and notes

Add screenshots or additional context for visual or behavioural changes.
