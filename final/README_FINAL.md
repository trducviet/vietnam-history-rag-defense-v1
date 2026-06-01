# Vietnam History RAG Chatbot - Final Demo Index

This `final/` folder is the official documentation and index layer for the final local demo. It does not contain moved runtime code, corpus files, FAISS indexes, or embedding caches.

## Current Clean Release Package

- Clean runnable package: `release/vietnam-history-rag-defense-v1/`
- Canonical profile: `stage20g2_candidate`
- Current UI: Stage21B user-centered web experience
- Release service mode: `RAG_RELEASE_PROFILE_ONLY=true`, which loads only the final profile.

Use the release package for slide rehearsal and delivery packaging. The larger
workspace remains the research/evidence archive and has not been deleted.

## Use This For Final Demo

- Final web URL: `http://localhost:3000/`
- Final chat endpoint: `POST /api/local-hybrid-chat`
- Final health endpoint: `GET /api/web-demo-health`
- Recommended commands: `cd vietnam-history-chatbot`, then `npm run rag:service` and `npm run dev`

## Do Not Use For Final Defense Demo

- `POST /api/demo-chat`
- `POST /api/chat`
- `npm run start` unless `dist/` has been rebuilt and verified

Running deprecated endpoints can reproduce old fallback behavior and should not be used for the final defense demo.

## Main Final Documents

- `FINAL_SYSTEM_STATE.md` - final runtime, data, index, and QA state.
- `FINAL_DEMO_RUNBOOK.md` - how to run the local demo.
- `FINAL_ENDPOINTS.md` - final, deprecated, and risky endpoints.
- `FINAL_REPORTS_INDEX.md` - final versus historical reports.
- `FINAL_QA_CAPTURE_INDEX.md` - latest QA capture evidence.
- `DO_NOT_MOVE_OR_DELETE.md` - paths that must stay in place unless code/config paths are updated.
- `FINAL_CLAIM_BOUNDARY.md` - allowed and forbidden defense claims.
- `FINAL_KNOWN_LIMITATIONS.md` - limitations to state honestly.

## Current Final Status

The final path is a local-first hybrid RAG web demo using BM25, local query embedding, FAISS vector search, and RRF k=30. Answer generation uses local Ollama and deterministic templates depending on intent. The final demo remains a controlled academic demo, not a production service.

## Current Stage20G5 / Stage21 Defense Baseline

- Default data profile for both public endpoints: `stage20g2_candidate`.
- Local/no-cloud primary defense endpoint: `POST /api/local-hybrid-chat`.
- Optional cloud answer-generation endpoint: `POST /api/9router-fast-chat`.
- Stage20G5 local gate: `79` cases, issue count `0`, cloud calls `0`, average/p95 latency `135.1 / 235.8 ms`.
- Stage20G5 cloud gate: `32` cases, issue count `0`, cloud LLM/API calls `32 / 32`, embedding calls `0`, average/p95 latency `4391.7 / 6656.3 ms`.
- Stage21 defense and screenshot package: `data_packs/defense/stage21_final_defense_package_and_screenshot_qa/`.

Read `FINAL_DEFENSE_PACKAGE_INDEX.md` first for the current defense package. Use local mode for no-cloud claims; API-fast remains explicitly cloud-backed.

## Current User Experience

Stage21B supersedes Stage21A for the visible website without changing the promoted runtime:

- `Tra cứu`: local/no-cloud answer path with readable citations.
- `Diễn giải AI`: optional online-AI wording from retrieved sources, visibly disclosed before use.
- Locally served Vietnamese typography, a restrained archival opening visual and responsive citation drawer form the current public presentation.
- Stage names, benchmark metrics and internal source identifiers remain outside the primary reading view.

Current UI report: `data_packs/reports/STAGE_21B_USER_CENTERED_VISUAL_SYSTEM_AND_MOTION_POLISH_REPORT.md`.
Current design system: `final/WEB_DESIGN_SYSTEM.md`.
Current verification: both modes were exercised on the Stage21B interface after enabling the local 9Router gateway. Use only `Tra cứu` when making no-cloud claims.

## Current Stage19F Runtime Default

- Default data profile: `stage19b3_candidate`
- Local no-cloud mode: `POST /api/local-hybrid-chat` uses Stage19B3 local FAISS and keeps cloud calls at `0`.
- Cloud/API mode: `POST /api/9router-fast-chat` uses the Stage19F cloud FAISS index and 9Router answer generation.
- Latest promotion report: `data_packs/reports/STAGE_19F_DUAL_DEFAULT_RUNTIME_PROMOTION_LOCAL_NO_CLOUD_AND_CLOUD_INDEXED_MODE_REPORT.md`

Only local mode should be used for no-cloud defense claims. Cloud/API mode is optional and must be labeled as cloud mode.

The Stage19F section above is historical evidence and is superseded for default-demo use by Stage20G5.
