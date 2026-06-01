# Final Defense Package Index

## Current Demonstration Baseline

- Runtime promotion: `DATA_PACKS_STAGE_20G5_PROMOTE_STAGE20G4_DEFAULT_AND_FINAL_DUAL_MODE_QA`
- Default profile: `stage20g2_candidate`
- Primary endpoint: `POST /api/local-hybrid-chat`
- Optional cloud endpoint: `POST /api/9router-fast-chat`
- Runtime defense package stage: `DATA_PACKS_STAGE_21_FINAL_DEFENSE_PACKAGE_AND_SCREENSHOT_QA`
- Current user-facing UI and screenshot stage: `DATA_PACKS_STAGE_21B_USER_CENTERED_VISUAL_SYSTEM_AND_MOTION_POLISH`

## Presentation Package

Folder:

- `data_packs/defense/stage21_final_defense_package_and_screenshot_qa/`

Use:

- `defense_package/DEFENSE_DEMO_SCRIPT.md` for live demonstration order.
- `defense_package/DEFENSE_METRICS_ONE_PAGE.md` for concise measured metrics.
- `defense_package/DEFENSE_CLAIM_BOUNDARY.md` for safe defense statements.
- `defense_package/DEFENSE_QA_EVIDENCE_INDEX.md` for review navigation.
- `screenshots/screenshot_inventory.json` for captured UI evidence.

The Stage21 screenshots document the earlier defense-oriented layout. For the currently displayed public-facing interface, use:

- `data_packs/web_experience/stage21b_user_centered_visual_system_and_motion_polish/screenshots/`
- `data_packs/reports/STAGE_21B_USER_CENTERED_VISUAL_SYSTEM_AND_MOTION_POLISH_REPORT.md`

## Authoritative Gate Evidence

Read `data_packs/reports/STAGE_20G5_PROMOTE_STAGE20G4_DEFAULT_AND_FINAL_DUAL_MODE_QA_REPORT.md` before relying on screenshots. It records the promoted default, local/no-cloud boundary, optional cloud behavior and executed QA metrics.

## Constraint

Only the local endpoint supports the no-cloud claim. The API-fast mode invokes 9Router for final answer generation in its validated Stage20G5 gate.
