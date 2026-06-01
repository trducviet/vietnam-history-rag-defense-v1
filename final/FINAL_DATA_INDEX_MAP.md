# Final Data And Index Map

## Current Default Retrieval - Stage20G5 / Stage20G2

This is the authoritative runtime data map for the current website and the
clean release package.

- Profile: `stage20g2_candidate`
- Corpus: `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/corpus/stage20g2_targeted_gap_repair_corpus_candidate.jsonl`
- Local FAISS: `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/index/local_faiss.index`
- Local metadata: `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/cache/local_embedding_metadata.jsonl`
- Local embeddings: `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/cache/local_embeddings.float32.npy`
- Records/vectors: `1049`

Both current endpoints retrieve from this local index by default. Cloud mode
calls 9Router for final wording only; default cloud embedding calls remain
zero. Sections below record historical or experimental indexes.

## Local No-Cloud Index
- Historical baseline, not current promoted default:
- `data_packs/embeddings/stage11b_local_embedding_cache_build_no_cloud/index/faiss.index`
- `data_packs/embeddings/stage11b_local_embedding_cache_build_no_cloud/cache/embedding_metadata.jsonl`
- `data_packs/embeddings/stage11b_local_embedding_cache_build_no_cloud/cache/embeddings.float32.npy`

## Stage14C Cloud/API Index
- `data_packs/embeddings/stage14c_9router_cloud_embedding_index_and_dual_retrieval/index/faiss.index`
- `data_packs/embeddings/stage14c_9router_cloud_embedding_index_and_dual_retrieval/cache/embedding_metadata.jsonl`
- `data_packs/embeddings/stage14c_9router_cloud_embedding_index_and_dual_retrieval/cache/embeddings.float32.npy`
- Model: `text-embedding-3-small`
- Dimension: `1536`
- Vectors: `526`

Do not mix local query embeddings with the Stage14C cloud FAISS index, and do not mix 9Router query embeddings with the Stage11B local FAISS index.

## Stage19F Default Data And Indexes

After Stage19F, the default profile is `stage19b3_candidate`.

Local/no-cloud default:
- Corpus: `data_packs/human_gold/stage19b3_targeted_unseen_retrieval_repair_no_cloud/corpus/stage19b3_repaired_1930_1975_corpus_candidate.jsonl`
- Local FAISS: `data_packs/human_gold/stage19b3_targeted_unseen_retrieval_repair_no_cloud/index/local_faiss.index`
- Local metadata: `data_packs/human_gold/stage19b3_targeted_unseen_retrieval_repair_no_cloud/cache/local_embedding_metadata.jsonl`
- Local embeddings: `data_packs/human_gold/stage19b3_targeted_unseen_retrieval_repair_no_cloud/cache/local_embeddings.float32.npy`

Cloud/API default:
- Cloud FAISS: `data_packs/human_gold/stage19f_dual_default_runtime_promotion_local_no_cloud_and_cloud_indexed_mode/cloud_index/cloud_faiss.index`
- Cloud metadata: `data_packs/human_gold/stage19f_dual_default_runtime_promotion_local_no_cloud_and_cloud_indexed_mode/cloud_cache/cloud_embedding_metadata.jsonl`
- Cloud embeddings: `data_packs/human_gold/stage19f_dual_default_runtime_promotion_local_no_cloud_and_cloud_indexed_mode/cloud_cache/cloud_embeddings.float32.npy`
- Embedding model: `text-embedding-3-small`
- Dimension: `1536`
- Vectors: `977`

Do not move these files without updating `scripts/web-demo/persistent-rag-runtime-service.py`.

## Stage20E Default Data And Indexes

After Stage20E, the default profile is `stage20d2_candidate`.

Local/no-cloud default:
- Corpus: `data_packs/human_gold/stage20d2_residual_followup_citation_repair/corpus/stage20d2_repaired_followup_citation_corpus_candidate.jsonl`
- Local FAISS: `data_packs/human_gold/stage20d2_residual_followup_citation_repair/index/local_faiss.index`
- Local metadata: `data_packs/human_gold/stage20d2_residual_followup_citation_repair/cache/local_embedding_metadata.jsonl`
- Local embeddings: `data_packs/human_gold/stage20d2_residual_followup_citation_repair/cache/local_embeddings.float32.npy`
- Records: 1004
- Direct records: 479
- Citation-ready records: 477
- Vectors: 1004

API-fast default:
- Retrieval provider: local
- Embedding: local `intfloat/multilingual-e5-base`
- Vector index: Stage20D2 local FAISS
- Cloud embedding calls in default path: 0
- 9Router answer generation remains optional and explicit for cases that need API synthesis.

Do not move these Stage20D2 files without updating `scripts/web-demo/persistent-rag-runtime-service.py` and the default profile configuration in `vietnam-history-chatbot/.env`.

## Stage20E2 Current Default Data And Index

Stage20E2 promotes `stage20d3_candidate` as the current default for both public endpoints.

Local retrieval used by local/no-cloud and default API-fast modes:
- Corpus: `data_packs/human_gold/stage20d3_residual_template_polish_and_full_dual_mode_capture/corpus/stage20d3_repaired_template_polish_corpus_candidate.jsonl`
- Local FAISS: `data_packs/human_gold/stage20d3_residual_template_polish_and_full_dual_mode_capture/index/local_faiss.index`
- Local metadata: `data_packs/human_gold/stage20d3_residual_template_polish_and_full_dual_mode_capture/cache/local_embedding_metadata.jsonl`
- Local embeddings: `data_packs/human_gold/stage20d3_residual_template_polish_and_full_dual_mode_capture/cache/local_embeddings.float32.npy`
- Records/vectors: `1016`

API-fast uses this same local retrieval by default and calls 9Router only for answer-generation policies that are not resolved by templates/guards. Stage20D2 remains intact for rollback.

## Stage20G5 Current Default Data And Index

Stage20G5 promotes `stage20g2_candidate` as the current default for both public endpoints.

Local retrieval used by local/no-cloud and default API-fast modes:
- Corpus: `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/corpus/stage20g2_targeted_gap_repair_corpus_candidate.jsonl`
- Local FAISS: `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/index/local_faiss.index`
- Local metadata: `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/cache/local_embedding_metadata.jsonl`
- Local embeddings: `data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/cache/local_embeddings.float32.npy`
- Records/vectors: `1049`

API-fast uses this same local retrieval by default and calls 9Router for final answer generation. Cloud embedding remains disabled by default in Stage20G5.

Do not move these Stage20G2 files without updating `scripts/web-demo/persistent-rag-runtime-service.py`, `vietnam-history-chatbot/src/api/server.ts`, and `vietnam-history-chatbot/.env`.
