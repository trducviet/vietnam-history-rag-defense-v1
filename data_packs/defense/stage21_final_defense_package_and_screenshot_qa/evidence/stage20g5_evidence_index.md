# Stage20G5 Evidence Index For Defense

Stage21 uses Stage20G5 as the verified promoted runtime baseline. Screenshot QA is a local-only presentation check and does not replace the executed dual-mode gate.

## Primary Stage20G5 Evidence

| Evidence | Path | Use in defense |
|---|---|---|
| Final gate report | `data_packs/reports/STAGE_20G5_PROMOTE_STAGE20G4_DEFAULT_AND_FINAL_DUAL_MODE_QA_REPORT.md` | Promotion decision and metrics |
| Machine report | `data_packs/reports/STAGE_20G5_PROMOTE_STAGE20G4_DEFAULT_AND_FINAL_DUAL_MODE_QA_REPORT.json` | Structured metrics |
| Local raw outputs | `data_packs/runtime_promotion/stage20g5_promote_stage20g4_default_and_final_dual_mode_qa/outputs/local_default_outputs.jsonl` | Local answer evidence |
| Cloud raw outputs | `data_packs/runtime_promotion/stage20g5_promote_stage20g4_default_and_final_dual_mode_qa/outputs/cloud_default_outputs.jsonl` | Cloud answer evidence |
| Dual-mode raw capture | `data_packs/runtime_promotion/stage20g5_promote_stage20g4_default_and_final_dual_mode_qa/raw_capture/default_dual_mode_questions_answers_raw.jsonl` | Reviewable Q/A capture |
| Gap matrix | `data_packs/runtime_promotion/stage20g5_promote_stage20g4_default_and_final_dual_mode_qa/gap_matrix/stage20g5_default_gap_matrix.md` | Residual gap evidence |
| Governance audit | `data_packs/runtime_promotion/stage20g5_promote_stage20g4_default_and_final_dual_mode_qa/governance/stage20g5_governance_audit.json` | Cloud/no-mutation boundary |

## Promoted Runtime Facts

- Default profile for local and API endpoint: `stage20g2_candidate`.
- Local gate: `79` cases, average/min score `10.0 / 10.0`, issue count `0`, average/p95 latency `135.1 / 235.8 ms`, cloud calls `0`.
- Cloud gate: `32` cases, average/min score `10.0 / 10.0`, issue count `0`, average/p95 latency `4391.7 / 6656.3 ms`, cloud API/LLM calls `32 / 32`, cloud embedding calls `0`.
- Scope boundary: these are gate results under tested conditions, not certification of every future free-form query.

## Stage21 Added Evidence

- Five visual captures under `screenshots/`.
- Four local-only endpoint captures under `qa/screenshot_query_runtime_capture.jsonl`.
- UI visible-text audit under `qa/ui_visible_text_audit.json`.
- No-cloud screenshot QA summary under `qa/local_no_cloud_screenshot_qa_summary.json`.
