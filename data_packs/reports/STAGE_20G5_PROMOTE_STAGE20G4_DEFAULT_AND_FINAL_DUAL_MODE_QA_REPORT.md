# STAGE 20G5 — Promote Stage20G4 Default And Final Dual-Mode QA

## 1. Executive Summary
- Status: `20G5_PROMOTION_PASSED_READY_FOR_FINAL_DEMO`
- Default local profile: `stage20g2_candidate`
- Default API profile: `stage20g2_candidate`
- Service version/default: `stage20g5` / `stage20g2_candidate`
- Web health API vector index: `stage20g2_candidate_local_faiss`
- Request-level `data_profile` omitted in gate: `true`
- Local no-cloud preserved: `true`, local cloud calls `0`

## 2. Promotion Inputs
- Stage20G4 status: `20G4_RESIDUAL_TIMELINE_AND_CLOUD_GUARD_REPAIR_PASSED_CLEAN_READY_FOR_PROMOTION_GATE`
- Stage20G4 remaining gaps: `0`
- Stage20G4 local/cloud avg score: `10.0` / `10.0`

## 3. What Changed
- Persistent service fallback default now prefers `stage20g2_candidate`.
- Express local/API default profiles now use `stage20g2_candidate`.
- Web UI default local/API profile now uses `stage20g2_candidate`.
- `.env` profile values now point to `stage20g2_candidate`.
- Final docs now include Stage20G5 as current default.

## 4. Smoke Results
- Cases: `10`
- Runtime errors: `0`
- Profiles seen: `['stage20g2_candidate']`

## 5. Default Dual-Mode Gate
| Mode | Cases | Avg | Min | Issues | Avg latency ms | P95 ms | Cloud calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| local_no_cloud | 79 | 10.0 | 10.0 | 0 | 135.1 | 235.8 | 0 |
| api_9router_fast | 32 | 10.0 | 10.0 | 0 | 4391.7 | 6656.3 | API 32, LLM 32, embedding 0 |

Remaining gaps: `0`

## 6. Governance
- Active corpus mutation: `false`
- Source mutation: `false`
- Embedding/index rebuild: `false`
- FAISS mutation: `false`
- Default runtime changed: `true`
- Secret leak detected in Stage20G5 artifacts: `false`

## 7. Warnings
- Cloud mode remains LLM-bound and slower than local mode.
- `npm run build` still fails due pre-existing TypeScript errors in historical `scripts/data-pack` files; endpoint runtime QA passed via dev server.

## 8. Decision
`20G5_PROMOTION_PASSED_READY_FOR_FINAL_DEMO`

## 9. Next Recommended Stage
`DATA_PACKS_STAGE_21_FINAL_DEFENSE_PACKAGE_AND_SCREENSHOT_QA`
