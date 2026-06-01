# Stage21 Rollback Instructions

Stage21 adds a defense package, a local screenshot capture script and updates visible defense-facing static copy. It does not modify corpus, indexes, retrieval or answer logic.

## Documentation Rollback

If this package should no longer be treated as current, remove its links from:

- `final/FINAL_DEFENSE_PACKAGE_INDEX.md`
- `final/FINAL_SCREENSHOT_QA_INDEX.md`
- the Stage21 report/manifest

Retain the Stage20G5 report as authoritative runtime evidence.

## Visible Copy Rollback

Only the Stage21-visible metric/badge text in `vietnam-history-chatbot/public/index.html` was aligned with Stage20G5. Restoring older visible labels is not recommended because Stage20G5 is the current promoted default.

## Runtime Rollback

No runtime rollback is required for Stage21. Stage20G5 profile rollback remains documented in `final/STAGE20G5_DEFAULT_PROMOTION_ADDENDUM.md`.
