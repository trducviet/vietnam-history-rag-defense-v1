# DATA PIPELINE AUDIT

> **Audit Date:** 2026-05-17T03:36+07:00 | **Mode:** READ-ONLY

---

## 1. Data Flow Diagram

```
Raw Data Sources (Wikipedia, Encyclopaedia Britannica, Museum articles, Official docs)
  │
  ▼
corpus/events.jsonl (434 records, full rich schema)
corpus/sources.jsonl (104 source records)
corpus/synthesis/*.jsonl (100 synthesis docs)
  │
  ▼ [Pre-built offline — NOT built by chatbot code]
corpus/runtime/events_indexable.jsonl (427 canonical event docs)
corpus/runtime/synthesis_indexable.jsonl (101 canonical synthesis docs)
  │
  ▼ [scripts/ingest.ts — RUNTIME]
┌─────────────────────────────────────────────┐
│ data-loader.ts                              │
│  • parseJsonl events_indexable.jsonl        │
│  • parseJsonl synthesis_indexable.jsonl      │
│  • load events.jsonl → enrichment map       │
│  • enrichEventDoc() → semantic_features     │
│  • load sources.jsonl → source map          │
│  • load links/*.jsonl → entity/synth links  │
│  • load evaluation/*.jsonl → benchmark      │
└─────────────────────────────────────────────┘
  │
  ▼ [BM25 Index Build]
┌─────────────────────────────────────────────┐
│ bm25-index.ts                               │
│  • eventBM25.indexDocuments(canonicalEvents) │
│  • synthBM25.indexDocuments(canonicalSynth)  │
│  • BaselineTokenizer: NFKC → lowercase →    │
│    strip punctuation → whitespace split     │
│  • Field indexed: text_for_embedding        │
└─────────────────────────────────────────────┘
  │
  ▼ [Embedding Generation — REQUIRES API]
┌─────────────────────────────────────────────┐
│ embedding-generator.ts                      │
│  • model: text-embedding-3-large (3072 dim) │
│  • input: buildEmbeddingInput()             │
│  • cache: cache/*.json                      │
│  • Content-hash validation (SHA-256)        │
│  • --skip-embeddings flag available         │
└─────────────────────────────────────────────┘
  │
  ▼ [Vector Cache Load — NO API]
┌─────────────────────────────────────────────┐
│ vector-cache-loader.ts (Patch 10C)          │
│  • Loads cache/event_embeddings_10b.json    │
│  • Loads cache/synthesis_embeddings_10b.json│
│  • NEVER calls API — fails if cache missing │
│  • InMemoryVectorStore instances            │
└─────────────────────────────────────────────┘
  │
  ▼ [Runtime Pipeline — src/chat/pipeline.ts]
┌─────────────────────────────────────────────┐
│ 1. Scope Guard (scope-guard.ts)             │
│    → OOS detection, clarification check     │
│ 2. Query Router (query-router.ts)           │
│    → Intent classification, target indexes  │
│    → QueryFrame builder (semantic analysis) │
│ 3. Retrieval Orchestrator                   │
│    → Event lane: eventBM25 + eventVector    │
│    → Synthesis lane: synthBM25 + synthVector│
│    → Hybrid/BM25-only based on vector avail │
│ 4. Reranker + Hard-Negative Guard           │
│ 5. Evidence Selector                        │
│    → Primary/supporting/contrast roles      │
│ 6. Context Builder                          │
│    → Context bundle assembly                │
│    → Citation plan                          │
│    → Disambiguation notes                   │
│ 7. Answer Generator (gpt-5.4)              │
│    → Answer Verifier (deterministic)        │
│    → Citation Enricher (sources.jsonl)      │
│    → Output Cleaner (strip metadata leaks)  │
│    → Confidence Scorer                      │
│ 8. Capability Classifier (Patch 9I)         │
└─────────────────────────────────────────────┘
  │
  ▼
ChatResponse { answer, explanation, citations, confidence, related_events }
```

---

## 2. Script Inventory

### Core Pipeline Scripts

| Script | Purpose | Input | Output | Writes File | Calls API | Safe Read-Only |
|--------|---------|-------|--------|-------------|-----------|----------------|
| `scripts/ingest.ts` | Build BM25 + embeddings | Runtime corpus | In-memory indexes + cache/*.json | ✅ (cache) | ✅ (embeddings) | ❌ (writes cache, calls API) |
| `scripts/ingest.ts --skip-embeddings` | BM25 only | Runtime corpus | In-memory indexes | ❌ | ❌ | ✅ Safe |
| `scripts/run-retrieval-eval.ts` | Retrieval evaluation | evaluation/*.jsonl | reports/*.json | ✅ (report) | ❌ | ⚠️ (writes report only) |
| `scripts/run-qa-benchmark.ts` | QA benchmark | qa_benchmark.jsonl | reports/*.json | ✅ (report) | ✅ (generation) | ❌ |
| `scripts/run-hard-negative-check.ts` | Hard negative test | hard_negatives.jsonl | reports/*.json | ✅ (report) | ❌ | ⚠️ (writes report only) |
| `scripts/run-answer-quality-eval.ts` | Answer quality | Various | reports/*.json | ✅ (report) | ✅ | ❌ |
| `scripts/run-robustness-eval.ts` | Robustness eval | Built-in cases | reports/*.json | ✅ (report) | ❌ (rules only) | ⚠️ |
| `scripts/build-vector-index-10b.ts` | Build vector index | Runtime corpus | cache/*_10b.json | ✅ (cache) | ✅ (embeddings) | ❌ |
| `scripts/run-blind-generalization-eval.ts` | Blind eval | blind_*.jsonl | reports/*.json | ✅ (report) | ❌ | ⚠️ |

### Check/Verify Scripts (77 total)

Most `check-*.ts` and `verify-*.ps1` scripts:
- Read data files and analyze results
- Write to `reports/` directory
- DO NOT modify corpus or runtime data
- Some call API for generation tests

---

## 3. npm Scripts

| Script | Command | Safe | Notes |
|--------|---------|------|-------|
| `npm run dev` | `tsx watch src/api/server.ts` | ⚠️ | Starts server, calls API on queries |
| `npm run ingest` | `tsx scripts/ingest.ts` | ❌ | Writes cache, calls API |
| `npm run eval:retrieval` | `tsx scripts/run-retrieval-eval.ts` | ⚠️ | Writes report only |
| `npm run eval:qa` | `tsx scripts/run-qa-benchmark.ts` | ❌ | Calls API |
| `npm run eval:hard-neg` | `tsx scripts/run-hard-negative-check.ts` | ⚠️ | Writes report |
| `npm run build` | `tsc` | ✅ | TypeScript compile only |
| `npm run start` | `node dist/src/api/server.js` | ⚠️ | Production server |

---

## 4. Environment Configuration

**Config source:** `src/shared/config.ts` reads from `.env`:
- `OPENAI_API_KEY` — Required for LLM and embedding calls
- `DATA_PATH` — Default: `../vietnam_history_dataset_runtime_optimal_pack`
- `EMBEDDING_CACHE_PATH` — Legacy cache path
- `PORT` — Default: 3000
- `HYBRID_VECTOR_WEIGHT` — Default: 0.6

**Models:**
- Embedding: `text-embedding-3-large` (3072 dim)
- Router: `gpt-5-mini`
- Generation: `gpt-5.4`

---

## 5. Data Dependencies

```
events_indexable.jsonl ──→ data-loader.ts ──→ BM25 Event Index
                                           ──→ Vector Event Store (via cache)
events.jsonl ──→ data-loader.ts (enrichment only, NOT for indexing)
synthesis_indexable.jsonl ──→ data-loader.ts ──→ BM25 Synthesis Index
                                              ──→ Vector Synthesis Store (via cache)
sources.jsonl ──→ data-loader.ts ──→ Citation enrichment
event_entity_links.jsonl ──→ data-loader.ts ──→ Entity→Event reverse lookup
synthesis_event_links.jsonl ──→ data-loader.ts ──→ Synth↔Event bidirectional lookup
qa_benchmark.jsonl ──→ data-loader.ts ──→ Eval scripts
retrieval_queries.jsonl ──→ data-loader.ts ──→ Eval scripts
hard_negatives.jsonl ──→ data-loader.ts ──→ Hard-neg guard + eval scripts
```
