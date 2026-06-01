# Stage 21 Final Defense Package And Screenshot QA Report

## 1. Executive Summary

- Status: `21_FINAL_DEFENSE_PACKAGE_AND_SCREENSHOT_QA_PASSED_READY_FOR_DEFENSE`.
- Upstream runtime baseline: Stage20G5, default profile `stage20g2_candidate`.
- Primary defense endpoint: `POST /api/local-hybrid-chat`.
- Final package created: yes, under `data_packs/defense/stage21_final_defense_package_and_screenshot_qa/`.
- Local screenshot QA: `4` endpoint captures and `5` desktop/mobile screenshots.
- Runtime errors: `0`.
- Stage21 local capture cloud API/LLM/embedding calls: `0 / 0 / 0`.
- Average local capture request wall latency: `124.2 ms`.
- Defense-facing stale static UI labels were aligned to Stage20G5; runtime/RAG behavior was not changed.

## 2. Scope And Method

Stage21 packages the promoted runtime for a controlled thesis defense. It reads the authoritative Stage20G5 dual-mode gate, updates final-document pointers, and captures representative states of the running web UI.

The screenshot pass deliberately exercised local/no-cloud mode only. Cloud behavior and metrics in this report are referenced from Stage20G5 evidence and were not rerun for visual packaging.

## 3. Authoritative Runtime Baseline

| Item | Value |
|---|---|
| Promotion stage | `DATA_PACKS_STAGE_20G5_PROMOTE_STAGE20G4_DEFAULT_AND_FINAL_DUAL_MODE_QA` |
| Promoted default profile | `stage20g2_candidate` |
| Local endpoint | `POST /api/local-hybrid-chat` |
| API-fast endpoint | `POST /api/9router-fast-chat` |
| Service health during Stage21 | ready, version `stage20g5` |

Stage20G5 gate metrics:

| Metric | Local no-cloud | API-fast/cloud |
|---|---:|---:|
| Cases executed | 79 | 32 |
| Average/min score on executed gate | 10.0 / 10.0 | 10.0 / 10.0 |
| Issue count | 0 | 0 |
| Average/p95 latency | 135.1 / 235.8 ms | 4391.7 / 6656.3 ms |
| Cloud API/LLM calls | 0 / 0 | 32 / 32 |
| Cloud embedding calls | 0 | 0 |

## 4. Stage21 Presentation Changes

The static initial view in `vietnam-history-chatbot/public/index.html` was aligned to the promoted default:

- Status badges now show `LOCAL`, `NO-CLOUD`, `1930-1975 GOLD`, `STAGE20G5 FINAL`, `DEFAULT`.
- The final-gate panel shows Stage20G5 local and cloud measured latency, local case count and residual gap count.
- The panel explicitly states that the result applies to tested conditions and is not a production-ready claim.

A reproducible local capture utility was added at `scripts/web-demo/stage21-final-defense-screenshot-capture.mjs`. It uses a temporary headless-Chrome profile and removes the transient profile after capture.

## 5. Screenshot QA Results

| Screenshot | Viewport | Demonstrated State |
|---|---:|---|
| `01_local_home_desktop.png` | 1440 x 1080 | Current default badges and Stage20G5 gate panel |
| `02_local_timeline_answer_sources_desktop.png` | 1440 x 1080 | Timeline response, source cards and RAG detail |
| `03_local_invalid_date_guard_desktop.png` | 1440 x 1080 | Invalid-date early guard |
| `04_local_oos_guard_desktop.png` | 1440 x 1080 | Out-of-scope early guard |
| `05_local_exact_date_sources_mobile.png` | 390 x 844 | Mobile exact-date source-card panel |

Visible-text audit:

- Stale `STAGE15G DEFAULT` visible: `false`.
- Stale `~22.9s` latency visible: `false`.
- Current `STAGE20G5 FINAL` visible: `true`.

## 6. Runtime Capture Results

| Query State | Endpoint | Profile | Service | Citations Returned | Cloud API Calls |
|---|---|---|---|---:|---:|
| Year timeline, 1930 | `/api/local-hybrid-chat` | `stage20g2_candidate` | `persistent_service` | 3 | 0 |
| Invalid date, 99/99/1930 | `/api/local-hybrid-chat` | `stage20g2_candidate` | `persistent_service` | 0 | 0 |
| OOS, gold price today | `/api/local-hybrid-chat` | `stage20g2_candidate` | `persistent_service` | 0 | 0 |
| Exact date, 30/4/1975 | `/api/local-hybrid-chat` | `stage20g2_candidate` | `persistent_service` | 1 | 0 |

The full returned answers and selected debug fields are recorded in `qa/screenshot_query_runtime_capture.jsonl`. Stage21 does not independently score answer correctness.

A final post-package sanity request confirmed service version `stage20g5`, default profile `stage20g2_candidate`, `persistent_service` delivery, one citation for the exact-date query, and zero local cloud calls; it is recorded in `qa/final_endpoint_validation.json`.

## 7. Defense Package Contents

- `defense_package/DEFENSE_DEMO_SCRIPT.md`: live demonstration order and spoken boundary.
- `defense_package/DEFENSE_METRICS_ONE_PAGE.md`: compact gate and screenshot QA metrics.
- `defense_package/DEFENSE_CLAIM_BOUNDARY.md`: supported and unsupported defense claims.
- `defense_package/DEFENSE_QA_EVIDENCE_INDEX.md`: evidence review path.
- `defense_package/DEFENSE_SCREENSHOT_GUIDE.md`: screenshot usage and caption guidance.
- `final/FINAL_DEFENSE_PACKAGE_INDEX.md` and `final/FINAL_SCREENSHOT_QA_INDEX.md`: root final pointers.
- `final/README_FINAL.md`, `final/FINAL_REPORTS_INDEX.md`, and machine-readable final indexes were aligned so Stage20G5/Stage21 are presented as current rather than historical defaults.

## 8. No-Cloud And Secret Governance

- Stage21 screenshot runtime mode: `local_no_cloud`.
- Stage21 local cloud API/LLM/embedding calls: `0 / 0 / 0`.
- Cloud rerun during screenshot pass: `false`.
- Corpus/source mutation: `false`.
- Embedding rebuild or FAISS mutation: `false`.
- Secret value copied to Stage21 artifacts: `false`.
- Public scan only found a backend configuration variable name in an existing UI warning; no API key value was found.

## 9. Remaining Warnings

- Stage20G5 metrics demonstrate the executed gate and controlled demo scope; they are not universal correctness certification.
- Optional API-fast/cloud mode remains substantially slower than local in the Stage20G5 gate because final prose generation is cloud-backed.
- Stage20G5 recorded pre-existing TypeScript build errors in historical data-pack scripts; running endpoint QA through the development runtime succeeded.

## 10. Decision

`21_FINAL_DEFENSE_PACKAGE_AND_SCREENSHOT_QA_PASSED_READY_FOR_DEFENSE`

The promoted local/no-cloud demo is documented and visually captured for controlled defense use. The optional API-fast path remains separately identified as cloud-backed.

## 11. Next Recommended Stage

Proceed to defense slide/script assembly using the Stage21 package and the Stage20G5 gate as the evidence baseline. Any future product-facing polish should remain claim-bounded and avoid changing the promoted runtime immediately before defense.
