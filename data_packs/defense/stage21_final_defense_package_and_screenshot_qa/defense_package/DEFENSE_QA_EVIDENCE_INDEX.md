# Defense QA Evidence Index

## Recommended Review Order

1. `data_packs/reports/STAGE_20G5_PROMOTE_STAGE20G4_DEFAULT_AND_FINAL_DUAL_MODE_QA_REPORT.md`
2. `data_packs/defense/stage21_final_defense_package_and_screenshot_qa/defense_package/DEFENSE_METRICS_ONE_PAGE.md`
3. `data_packs/defense/stage21_final_defense_package_and_screenshot_qa/screenshots/screenshot_inventory.json`
4. `data_packs/defense/stage21_final_defense_package_and_screenshot_qa/qa/screenshot_query_runtime_capture.jsonl`
5. `data_packs/reports/STAGE_21_FINAL_DEFENSE_PACKAGE_AND_SCREENSHOT_QA_REPORT.md`

## Visual Evidence

| Screenshot | Purpose |
|---|---|
| `01_local_home_desktop.png` | Stage20G5 final badges and gate metrics |
| `02_local_timeline_answer_sources_desktop.png` | Timeline answer, citations and RAG debug |
| `03_local_invalid_date_guard_desktop.png` | Invalid-date early guard |
| `04_local_oos_guard_desktop.png` | Out-of-scope early guard |
| `05_local_exact_date_sources_mobile.png` | Mobile exact-date source panel |

## Raw Evidence

- Stage20G5 complete raw dual-mode capture remains the authoritative gate evidence.
- Stage21 `screenshot_query_runtime_capture.jsonl` captures the local queries used to verify the screenshot states.
- The screenshot pass intentionally did not run cloud mode; cloud facts are linked from Stage20G5.
