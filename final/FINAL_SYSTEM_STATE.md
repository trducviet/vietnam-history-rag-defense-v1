# Final System State

## Authoritative Current State - Stage20G5 / Stage21B / Stage22A Package

This section supersedes older promotion sections retained below as historical
lineage. The current default profile for both public endpoints is
`stage20g2_candidate`.

- Local/no-cloud endpoint: `POST /api/local-hybrid-chat`
- Optional cloud answer endpoint: `POST /api/9router-fast-chat`
- Health endpoint: `GET /api/web-demo-health`
- Persistent service: `scripts/web-demo/persistent-rag-runtime-service.py`
- Clean release package: `release/vietnam-history-rag-defense-v1/`
- Release-only startup flag: `RAG_RELEASE_PROFILE_ONLY=true`
- Visible UI baseline: Stage21B user-centered web experience

Current retrieval corpus/index:

- `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/corpus/stage20g2_targeted_gap_repair_corpus_candidate.jsonl`
- `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/index/local_faiss.index`
- `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/cache/local_embeddings.float32.npy`
- `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/cache/local_embedding_metadata.jsonl`

Runtime behavior:

- Local mode uses Stage20G2 local embedding, FAISS, BM25 and RRF; cloud calls are zero.
- Cloud UI mode uses the same local Stage20G2 retrieval and calls 9Router only for final answer generation; it is explicitly cloud-backed.
- Stage11B and the original dataset paths described later in this document are baseline/compatibility inputs, not the promoted retrieval profile.

Current verification evidence:

- `data_packs/reports/STAGE_20G5_PROMOTE_STAGE20G4_DEFAULT_AND_FINAL_DUAL_MODE_QA_REPORT.md`
- `data_packs/reports/STAGE_21B_USER_CENTERED_VISUAL_SYSTEM_AND_MOTION_POLISH_REPORT.md`

## Project

Vietnam History RAG Chatbot

## Historical Baseline Runtime Mode

Local hybrid RAG, no-cloud demo path.

## Final Endpoints

- Chat: `POST /api/local-hybrid-chat`
- Health: `GET /api/web-demo-health`

## Final Runtime Files

- `vietnam-history-chatbot/src/api/server.ts`
- `scripts/web-demo/local-hybrid-chat-cli.py`
- `scripts/data-pack/stage13a-local-runtime-demo-tuning-no-cloud.py`

## Final Frontend Files

- `vietnam-history-chatbot/public/index.html`
- `vietnam-history-chatbot/public/app.js`
- `vietnam-history-chatbot/public/styles.css`

## Historical Baseline Corpus Inputs

- `vietnam_history_dataset_runtime_optimal_pack/corpus/runtime/combined_runtime_hybrid.jsonl`
- `vietnam_history_dataset_runtime_optimal_pack/corpus/sources.jsonl`

## Historical Baseline FAISS / Embedding Inputs

- `data_packs/embeddings/stage11b_local_embedding_cache_build_no_cloud/index/faiss.index`
- `data_packs/embeddings/stage11b_local_embedding_cache_build_no_cloud/cache/embedding_metadata.jsonl`
- `data_packs/embeddings/stage11b_local_embedding_cache_build_no_cloud/cache/embeddings.float32.npy`

## Retrieval

BM25 + local query embedding + FAISS vector search + RRF k=30.

## Answer Generation

Local LLM via Ollama and deterministic templates depending on intent.

## Answer Guards

The final path includes generalized answer quality guard, date/evidence guard, metadata cleaning, and source/citation guard.

## Final Report

- `data_packs/final_report/Vietnam_History_RAG_Final_Report.md`

## Final QA Capture

Latest QA capture folder:

- `data_packs/web_demo/stage13d_qa_capture_no_evaluation_no_cloud/`

Important outputs:

- `qa_capture_answers_only.md`
- `qa_capture_outputs.jsonl`
- `qa_capture_debug_summary.json`
- `no_cloud_governance_qa_capture.json`

## Previous Runtime Profile (Stage20E)

After Stage20E, the default runtime profile is `stage20d2_candidate` for both public demo endpoints:

- local/no-cloud endpoint: `POST /api/local-hybrid-chat`
- API-fast endpoint: `POST /api/9router-fast-chat`
- service health signal: `persistent_rag_service.health.data_profiles.default = stage20d2_candidate`
- local full QA: 1050 cases, average score 9.94, score >= 9 rate 0.977, runtime errors 0, critical issues 0, local cloud calls 0
- cloud stratified QA: 250 cases, average score 9.75, score >= 9 rate 0.904, runtime errors 0, critical issues 0, cloud embedding calls 0

Latest Stage20E report:

- `data_packs/reports/STAGE_20E_PROMOTE_STAGE20D2_DEFAULT_AND_FINAL_DUAL_MODE_QA_REPORT.md`
- `data_packs/reports/STAGE_20E_PROMOTE_STAGE20D2_DEFAULT_AND_FINAL_DUAL_MODE_QA_REPORT.json`

## Current Runtime Profile (Stage20E2)

Stage20E2 promotes `stage20d3_candidate` as the default for both public demo endpoints:

- local/no-cloud: `POST /api/local-hybrid-chat`
- optional API-fast: `POST /api/9router-fast-chat`
- retrieval in both default modes: local embedding + Stage20D3 local FAISS + BM25 + RRF
- local QA: `1050` cases, average/min score `10.0`, runtime errors `0`, cloud calls `0`
- cloud endpoint QA: `250` stratified cases, average/min score `10.0`, runtime errors `0`, cloud embedding calls `0`, cloud LLM calls `2`

Cloud endpoint QA is template-first: the cloud result does not claim that all `250` answers were generated by 9Router.

Latest Stage20E2 report:

- `data_packs/reports/STAGE_20E2_PROMOTE_STAGE20D3_DEFAULT_AND_FINAL_DUAL_MODE_QA_REPORT.md`
- `data_packs/reports/STAGE_20E2_PROMOTE_STAGE20D3_DEFAULT_AND_FINAL_DUAL_MODE_QA_REPORT.json`

## Current Local Runtime Profile (Stage20F2)

Stage20F2 promotes `stage20f1_local_style_candidate` as the default for the local/no-cloud endpoint:

- local/no-cloud: `POST /api/local-hybrid-chat`
- default local profile: `stage20f1_local_style_candidate`
- retrieval: local embedding + Stage20F1/Stage20F0 shared local FAISS + BM25 + RRF
- answer generation: Stage20F1 natural public-evidence templates
- local QA: `1050` cases, average/min score `9.999 / 9.2`, issue count `0`, runtime errors `0`, cloud calls `0`
- style QA: internal language `0`, comparison placeholder `0`, duplicated citation marker `0`, meaning limitation wording `0`

The optional API-fast endpoint remains on `stage20d3_candidate` by default until a dedicated cloud style-sync stage is completed.

Latest Stage20F2 report:

- `data_packs/reports/STAGE_20F2_PROMOTE_STAGE20F1_DEFAULT_AND_FINAL_QA_NO_CLOUD_REPORT.md`
- `data_packs/reports/STAGE_20F2_PROMOTE_STAGE20F1_DEFAULT_AND_FINAL_QA_NO_CLOUD_REPORT.json`

## Current Optional Cloud Runtime Profile (Stage20F3)

Stage20F3 keeps the local/no-cloud endpoint unchanged and updates the optional API-fast endpoint behavior:

- API-fast endpoint: `POST /api/9router-fast-chat`
- default API data profile: `stage20d3_candidate`
- retrieval: local embedding + Stage20D3 local FAISS + BM25 + RRF
- final answer generation: 9Router LLM for every successful cloud-mode request
- cloud embedding calls: `0`
- cloud LLM/API calls in Stage20F3 QA: `100 / 100`
- stratified QA: `100` cases, average/min score `10.0 / 10.0`, runtime errors `0`
- citation valid rate `1.0`, fake citation `0`, metadata leakage `0`

Stage20F3 is not a no-cloud claim. It is an optional cloud answer-style mode layered on top of local retrieval.

Latest Stage20F3 report:

- `data_packs/reports/STAGE_20F3_CLOUD_FORCE_LLM_FINAL_ANSWER_QA_REPORT.md`
- `data_packs/reports/STAGE_20F3_CLOUD_FORCE_LLM_FINAL_ANSWER_QA_REPORT.json`

## Current Runtime Profile (Stage20G5)

Stage20G5 promotes `stage20g2_candidate` as the current default for both public endpoints:

- local/no-cloud: `POST /api/local-hybrid-chat`
- optional API-fast: `POST /api/9router-fast-chat`
- default local profile: `stage20g2_candidate`
- default API profile: `stage20g2_candidate`
- retrieval in both default modes: local embedding + Stage20G2 local FAISS + BM25 + RRF
- local QA gate: `79` cases, average/min score `10.0 / 10.0`, runtime errors `0`, cloud calls `0`
- cloud QA gate: `32` cases, average/min score `10.0 / 10.0`, runtime errors `0`, cloud LLM/API calls `32 / 32`, cloud embedding calls `0`

Latest Stage20G5 report:

- `data_packs/reports/STAGE_20G5_PROMOTE_STAGE20G4_DEFAULT_AND_FINAL_DUAL_MODE_QA_REPORT.md`
- `data_packs/reports/STAGE_20G5_PROMOTE_STAGE20G4_DEFAULT_AND_FINAL_DUAL_MODE_QA_REPORT.json`

## No-Cloud Final Status

- `cloud_api_calls = 0`
- `cloud_llm_calls = 0`
- `cloud_embedding_calls = 0`
- `external_network_calls = 0`

## Known Limitations

- Local LLM latency can be high.
- The system is not production-ready.
- Automated human-gold style benchmarks exist, but they are not a substitute for independent human historical review.
- Corpus coverage and source certification are limited.
- Controlled demo questions are still recommended.
- Stage20G5 targeted residual gate is clean, but broad independent human historical review is still recommended before any production-like claim.
