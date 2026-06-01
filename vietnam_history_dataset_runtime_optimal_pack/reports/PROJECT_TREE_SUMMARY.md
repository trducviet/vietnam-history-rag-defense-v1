# PROJECT TREE SUMMARY

> **Audit Date:** 2026-05-17T03:36+07:00
> **Mode:** READ-ONLY — Không sửa code, không gọi API, không thay đổi corpus.

---

## 1. Cấu trúc tổng quan

```
vietnam_history_chatbot/
├── vietnam-history-chatbot/           ← SOURCE CODE (chatbot project)
│   ├── .env                           ← API keys (OPENAI_API_KEY, DATA_PATH, etc.)
│   ├── package.json                   ← npm scripts: dev, ingest, eval:*, build, start
│   ├── tsconfig.json                  ← TypeScript ES2022, NodeNext, strict
│   ├── src/                           ← Core source code (16 modules)
│   │   ├── api/server.ts              ← Express API server
│   │   ├── chat/pipeline.ts           ← Main RAG pipeline orchestrator
│   │   ├── context/context-builder.ts ← Context bundle assembly (51KB)
│   │   ├── evaluation/                ← Benchmark/eval runners
│   │   ├── evidence/                  ← Evidence selector + focus precision
│   │   ├── generation/                ← Answer generator, citation enricher, confidence scorer, answer verifier
│   │   ├── indexing/                  ← Semantic feature extractor, semantic taxonomy
│   │   ├── ingestion/                 ← Data loader, embedding generator
│   │   ├── llm/                       ← OpenAI chat compat, external API guard
│   │   ├── monitoring/                ← Query monitor
│   │   ├── policy/                    ← Answer policy, capability classifier
│   │   ├── reranking/                 ← Reranker, hard-negative guard
│   │   ├── retrieval/                 ← BM25 index, hybrid search, RRF fusion, orchestrator, vector cache
│   │   ├── routing/                   ← Query router, query frame builder, scope guard, entity collision map
│   │   ├── shared/                    ← Config, types (19KB), vector store
│   │   └── utils/                     ← Answer cleaner
│   ├── scripts/                       ← 77 scripts (eval, check, verify, build)
│   ├── reports/                       ← 226 files (reports + results JSON/CSV)
│   │   ├── *.md                       ← Patch logs, audit reports, review bundles
│   │   ├── *.json                     ← Results data files
│   │   ├── *.csv                      ← Triage tables
│   │   └── report_*/                  ← Archived report bundles per patch
│   ├── demo/                          ← Demo question sets (4 files)
│   ├── cache/                         ← Embedding caches (6 files, ~64MB total)
│   ├── public/                        ← Web demo UI (index.html, app.js, styles.css)
│   ├── docs/                          ← Evaluation methodology docs
│   ├── blind_generalization_*/        ← Blind test question packs
│   ├── capability_boundary_*/         ← Capability boundary test data
│   ├── dist/                          ← Compiled output
│   └── node_modules/                  ← Dependencies
│
└── vietnam_history_dataset_runtime_optimal_pack/  ← DATA PACK (source of truth)
    ├── manifest.json                  ← Package metadata + file listing
    ├── README.md                      ← Usage guide
    ├── corpus/
    │   ├── events.jsonl               ← Base events corpus (434 records, 2.3MB)
    │   ├── sources.jsonl              ← Source/citation provenance (104 records, 49KB)
    │   ├── runtime/
    │   │   ├── events_indexable.jsonl      ← Runtime event index (427 records, 981KB)
    │   │   ├── synthesis_indexable.jsonl   ← Runtime synthesis index (101 records, 304KB)
    │   │   └── combined_runtime_hybrid.jsonl ← Combined hybrid (526 records, 1.3MB)
    │   └── synthesis/
    │       ├── synthesis_all.jsonl         ← All synthesis (100 records, 573KB)
    │       ├── comparison_notes.jsonl      ← Comparison notes (18 records)
    │       ├── period_overviews.jsonl      ← Period overviews (8 records)
    │       ├── person_profiles.jsonl       ← Person profiles (32 records)
    │       ├── timeline_summaries.jsonl    ← Timeline summaries (26 records)
    │       └── treaty_explainers.jsonl     ← Treaty explainers (16 records)
    ├── links/
    │   ├── event_entity_links.jsonl    ← Event-entity links (1779 links)
    │   └── synthesis_event_links.jsonl ← Synthesis-event links (521 links)
    ├── evaluation/
    │   ├── qa_benchmark.jsonl          ← QA benchmark (48 questions)
    │   ├── retrieval_queries.jsonl     ← Retrieval queries (48 queries)
    │   └── hard_negatives.jsonl        ← Hard negatives (98 pairs)
    └── docs/
        └── use_notes.json
```

---

## 2. Vai trò từng thư mục

| Thư mục | Vai trò | Quan trọng |
|---------|---------|------------|
| `src/` | Core TypeScript source code cho RAG chatbot | **Critical** |
| `src/retrieval/` | BM25 index, hybrid search, RRF fusion, vector cache | **Critical** |
| `src/ingestion/` | Data loader, embedding generator | **Critical** |
| `src/generation/` | Answer generator, citation enricher, answer verifier | **Critical** |
| `src/routing/` | Query router, query frame builder, scope guard | **Critical** |
| `src/context/` | Context bundle builder (51KB, largest single file) | **Critical** |
| `src/evidence/` | Evidence selector, focus precision | **Critical** |
| `src/reranking/` | Reranker, hard-negative guard | High |
| `src/policy/` | Answer policy, capability classifier | High |
| `src/shared/` | Types (19KB), config, vector store | **Critical** |
| `scripts/` | 77 eval/check/verify scripts | High |
| `reports/` | 226 files — all patch logs and results | High |
| `demo/` | Demo question sets for presentation | Medium |
| `cache/` | Pre-built embedding caches (~64MB) | High |
| `public/` | Web demo UI frontend | Medium |
| `corpus/runtime/` | **Runtime corpus** — source of truth cho indexing | **Critical** |
| `corpus/events.jsonl` | Full corpus with enrichment metadata | **Critical** |
| `corpus/sources.jsonl` | Citation/provenance data | **Critical** |
| `corpus/synthesis/` | Synthesis sub-types (comparison, timeline, etc.) | High |
| `links/` | Entity and synthesis-event link graphs | High |
| `evaluation/` | Benchmark files for retrieval and QA eval | **Critical** |

---

## 3. Thư mục corpus runtime

**Primary runtime indexes (used for chatbot retrieval):**
- `corpus/runtime/events_indexable.jsonl` — 427 event docs
- `corpus/runtime/synthesis_indexable.jsonl` — 101 synthesis docs
- `corpus/runtime/combined_runtime_hybrid.jsonl` — 526 combined (single-index option)

**Enrichment source:**
- `corpus/events.jsonl` — 434 full records with rich metadata (retrieval, benchmark, classification, evidence)

---

## 4. Thư mục candidate/staging

**Hiện tại KHÔNG có thư mục candidate hay staging.**
Chưa có `data_packs/`, `candidate/`, `staging/` hay tương tự.

---

## 5. Thư mục benchmark/eval

- `evaluation/qa_benchmark.jsonl` — 48 QA questions với gold_answer
- `evaluation/retrieval_queries.jsonl` — 48 retrieval queries với target_record_ids
- `evaluation/hard_negatives.jsonl` — 98 hard negative pairs
- `blind_generalization_questions_v1.jsonl` — 115 blind generalization questions
- `capability_boundary_questions_9i.jsonl` — Capability boundary test
- `demo/demo_questions_local.json` — 14 local demo questions
- `demo/public_demo_questions.json` — Public demo questions

---

## 6. Web/demo

- `public/index.html` + `app.js` + `styles.css` — Web demo frontend
- `src/api/server.ts` — Express API server
- `demo/` — Question sets for demo presentation
