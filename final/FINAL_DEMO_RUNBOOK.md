# Final Demo Runbook

## Current Canonical Startup - Stage20G5 / Stage21B

For the full workspace:

```powershell
cd vietnam-history-chatbot
npm run rag:service
npm run dev
```

For the clean delivery package, use
`release/vietnam-history-rag-defense-v1/final/FINAL_RELEASE_DEMO_RUNBOOK.md`.
Its service launcher forces `stage20g2_candidate` only and excludes historical
profiles from the runnable package.

## 1. Preconditions

- Node dependencies are installed under `vietnam-history-chatbot/`.
- Ollama is installed and running locally.
- Local model `qwen2.5:3b-instruct` is available.
- Corpus, FAISS index, and embedding cache files listed in `FINAL_DATA_INDEX_MAP.md` are present.
- No internet or cloud API is required for the final local demo.

## 2. Start Backend and Web Demo

```powershell
cd vietnam-history-chatbot
npm run dev
```

This starts the TypeScript server from `src/api/server.ts`.

## 3. Health Check

Open or call:

```text
GET http://localhost:3000/api/web-demo-health
```

Expected high-level result:

- backend: `ok`
- no_cloud: `true`
- retrieval/faiss/bm25: `ok` or ready
- local hybrid endpoint: available

## 4. Final Chat Endpoint

```text
POST http://localhost:3000/api/local-hybrid-chat
```

Recommended request shape:

```json
{
  "message": "Những sự kiện nổi bật năm 1954 là gì?",
  "session_id": "demo_session",
  "demo_mode": true,
  "return_debug": true,
  "force_local_hybrid": true
}
```

## 5. Web Demo

Open:

```text
http://localhost:3000/
```

The frontend under `vietnam-history-chatbot/public/` calls `/api/local-hybrid-chat`.

## 6. Recommended Demo Questions

- `Những sự kiện nổi bật năm 1954 là gì?`
- `Ngày 30/4/1975 xảy ra sự kiện gì?`
- `Ngày 5/4/1854 xảy ra sự kiện gì?`
- `Nguồn nào cho thấy 30/4/1975 là mốc kết thúc chiến tranh ở Việt Nam?`
- `Giá vàng hôm nay thế nào?`

## 7. Caution List

- Comparison and entity questions may need careful review.
- Deep meaning questions can be slower.
- Local LLM latency may reach high p95.

## 8. Do Not Use

- `POST /api/demo-chat`
- `POST /api/chat`
- `npm run start` unless `dist/` has been rebuilt and verified.

## 9. Troubleshooting

- Endpoint 404: check that `npm run dev` is running.
- Health fails: check server logs and local file paths.
- Local LLM slow: pre-warm Ollama with one hidden query.
- FAISS/corpus missing: verify paths in `FINAL_DATA_INDEX_MAP.md`.
- Answer looks like old fallback behavior: verify the endpoint is `/api/local-hybrid-chat`.
- Any cloud call appears: stop the demo and inspect config immediately.

<!-- STAGE14E_PERSISTENT_SERVICE:START -->
## Stage 14E Persistent Service Startup

Preferred final-demo startup:

```bash
cd vietnam-history-chatbot
npm run rag:service
npm run dev
```

Optional warmup:

```bash
npm run demo:warmup
```

Health checks:
- `GET http://localhost:3000/api/web-demo-health`
- `GET http://127.0.0.1:31114/health`
- `GET http://127.0.0.1:31114/ready`

If the answer path looks slow or old, verify `served_by: persistent_service` in debug output.
<!-- STAGE14E_PERSISTENT_SERVICE:END -->

## Stage19F Default Runtime

Current default profile after Stage19F:

- Local/no-cloud endpoint: `POST /api/local-hybrid-chat`
- Cloud/API endpoint: `POST /api/9router-fast-chat`
- Default data profile for both: `stage19b3_candidate`

Expected health signal:

- `persistent_rag_service.health.version = stage19f`
- `persistent_rag_service.health.data_profiles.default = stage19b3_candidate`
- `persistent_rag_service.health.data_profiles.stage19b3_candidate_cloud_ready = true`

Do not add `data_profile=stage15g_candidate` unless intentionally testing an older rollback profile.

## Stage20E Current Default Runtime

Current default profile after Stage20E:

- Local/no-cloud endpoint: `POST /api/local-hybrid-chat`
- API-fast endpoint: `POST /api/9router-fast-chat`
- Default data profile for both: `stage20d2_candidate`
- API-fast retrieval default: local embedding + Stage20D2 local FAISS, not cloud embedding

Recommended startup:

```powershell
cd vietnam-history-chatbot
npm run rag:service
npm run dev
```

Expected health signal:

- `persistent_rag_service.health.version = stage20d2`
- `persistent_rag_service.health.data_profiles.default = stage20d2_candidate`
- `api_fast_mode.vector_index_provider = stage20d2_candidate_local_faiss`
- `api_fast_mode.cloud_embedding_default_disabled = true`

Do not add `data_profile=stage20b_candidate` or `data_profile=stage19b3_candidate` unless intentionally testing rollback.

## Stage20E2 Current Default Runtime

Stage20E2 supersedes Stage20E:

- Local/no-cloud endpoint: `POST /api/local-hybrid-chat`
- API-fast endpoint: `POST /api/9router-fast-chat`
- Current default data profile: `stage20d3_candidate`
- API-fast retrieval default: local embedding + Stage20D3 local FAISS

Expected health signals:

- `persistent_rag_service.health.version = stage20e2`
- `persistent_rag_service.health.data_profiles.default = stage20d3_candidate`
- `api_fast_mode.vector_index_provider = stage20d3_candidate_local_faiss`

For rollback only, set `RAG_DATA_PROFILE=stage20d2_candidate` and restart both service and web server.

## Stage20F2 Current Local Default Runtime

Stage20F2 supersedes Stage20E2 for the local/no-cloud demo path:

- Local/no-cloud endpoint: `POST /api/local-hybrid-chat`
- Current local default data profile: `stage20f1_local_style_candidate`
- API-fast endpoint: `POST /api/9router-fast-chat`
- API-fast default data profile remains: `stage20d3_candidate`
- Local retrieval: local embedding + Stage20F1/Stage20F0 shared local FAISS + BM25 + RRF
- Local answer style: Stage20F1 natural public-evidence templates

Expected health signals:

- `persistent_rag_service.health.version = stage20f2`
- `persistent_rag_service.health.data_profiles.default = stage20f1_local_style_candidate`
- `api_fast_mode.vector_index_provider = stage20d3_candidate_local_faiss`

Required `.env` profile split:

```text
RAG_DATA_PROFILE=stage20f1_local_style_candidate
RAG_API_DATA_PROFILE=stage20d3_candidate
```

For rollback to Stage20D3 local style, set `RAG_DATA_PROFILE=stage20d3_candidate` and restart both service and web server.

## Stage20F3 Optional Cloud LLM Final Mode

API-fast mode now sends `force_cloud_llm_final=true` by default from the web UI:

- endpoint: `POST /api/9router-fast-chat`
- data profile: `stage20d3_candidate`
- retrieval: local embedding + Stage20D3 local FAISS + BM25 + RRF
- answer generation: 9Router writes the final answer from retrieved context and guarded draft
- cloud embedding calls: `0`
- cloud LLM calls: `1` per successful cloud-mode request

Use this mode only when demonstrating optional cloud answer style. For thesis no-cloud proof, use `POST /api/local-hybrid-chat`.

Stage20F3 QA evidence:

- report: `data_packs/reports/STAGE_20F3_CLOUD_FORCE_LLM_FINAL_ANSWER_QA_REPORT.md`
- raw answers: `data_packs/cloud_style/stage20f3_cloud_force_llm_final_answer_qa/raw_capture/cloud_force_llm_answers_raw.jsonl`
- review markdown: `data_packs/cloud_style/stage20f3_cloud_force_llm_final_answer_qa/answers_review/cloud_force_llm_answers.md`

## Stage20G5 Current Default Runtime

Stage20G5 supersedes the Stage20F2/F3 default split:

- Local/no-cloud endpoint: `POST /api/local-hybrid-chat`
- API-fast endpoint: `POST /api/9router-fast-chat`
- Current default data profile for both: `stage20g2_candidate`
- API-fast retrieval default: local embedding + Stage20G2 local FAISS
- API-fast answer behavior: 9Router final answer from retrieved context, with cloud embedding calls `0`

Expected health signals:

- `persistent_rag_service.health.version = stage20g5`
- `persistent_rag_service.health.data_profiles.default = stage20g2_candidate`
- `api_fast_mode.vector_index_provider = stage20g2_candidate_local_faiss`

Required `.env` profile values:

```text
RAG_DATA_PROFILE=stage20g2_candidate
RAG_API_DATA_PROFILE=stage20g2_candidate
RAG_API_RETRIEVAL_PROVIDER=local
```

For rollback to the previous split, set:

```text
RAG_DATA_PROFILE=stage20f1_local_style_candidate
RAG_API_DATA_PROFILE=stage20d3_candidate
```
