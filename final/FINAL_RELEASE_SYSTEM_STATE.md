# Final Release System State

## Canonical Runtime

- Project: Vietnam History RAG Chatbot / Su Viet web experience
- Release profile: `stage20g2_candidate`
- Service mode: `RAG_RELEASE_PROFILE_ONLY=true`
- Local endpoint: `POST /api/local-hybrid-chat`
- Optional cloud endpoint: `POST /api/9router-fast-chat`
- Health endpoint: `GET /api/web-demo-health`

## Runtime Files

- `vietnam-history-chatbot/src/api/server.ts`
- `scripts/web-demo/start-release-service.py`
- `scripts/web-demo/persistent-rag-runtime-service.py`
- `scripts/data-pack/stage20g2-targeted-blind-holdout-gap-repair.py`
- `scripts/data-pack/stage20f1-local-style-human-review-promotion-gate-no-cloud.py`
- `scripts/data-pack/stage20f0-local-answer-naturalness-public-evidence-render-polish-no-cloud.py`
- `scripts/data-pack/stage16-unified-canonical-corpus-v16.py`

## Canonical Retrieval Data

- `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/corpus/stage20g2_targeted_gap_repair_corpus_candidate.jsonl`
- `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/index/local_faiss.index`
- `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/cache/local_embeddings.float32.npy`
- `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/cache/local_embedding_metadata.jsonl`

The `vietnam_history_dataset_runtime_optimal_pack/` folder is included because
the Express server initializes its legacy compatibility dataset during boot.
It is not the promoted final retrieval profile.

## Mode Boundary

| Mode | Retrieval | Final generation | Cloud claim |
|---|---|---|---|
| Local / Tra cuu | Stage20G2 local BM25 + embedding + FAISS + RRF | local templates/Ollama policy | no-cloud |
| Cloud / Dien giai AI | Same Stage20G2 local retrieval | 9Router final answer generation | explicitly cloud-backed |

## Evidence Included

- Stage20G5 runtime promotion and dual-mode QA report.
- Stage21 defense screenshot QA report.
- Stage21B user-centered web experience report and screenshots.

## Limitations

- Cloud mode depends on a locally configured 9Router gateway and has higher LLM latency.
- The package is designed for controlled academic demonstration, not production.
- Legacy endpoints remain in server source for compatibility but are excluded from the recommended run path.
