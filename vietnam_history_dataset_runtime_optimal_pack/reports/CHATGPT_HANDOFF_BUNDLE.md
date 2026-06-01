# CHATGPT HANDOFF BUNDLE

> **Created:** 2026-05-17T03:36+07:00
> **Purpose:** Tóm tắt để gửi cho ChatGPT phân tích tiếp

---

## 1. Project Overview

**Vietnamese Historical RAG Chatbot** — Hệ thống chatbot trả lời câu hỏi lịch sử Việt Nam (1858–2000) dựa trên Retrieval-Augmented Generation.

- **Tech stack:** TypeScript, Express, OpenAI API (GPT-5.4, text-embedding-3-large)
- **Architecture:** Dual-index (Event + Synthesis) → BM25 + Vector → RRF Fusion → Reranking → Evidence Selection → Context Building → Answer Generation + Verification
- **Data:** 427 events, 101 synthesis docs, 104 sources, 48 QA benchmark, 98 hard negatives
- **Status:** Working system with web demo, eval pipeline, 10+ patch iterations

---

## 2. Data Files Quan Trọng Nhất

| Priority | File | Records | Role |
|----------|------|---------|------|
| 1 | `corpus/runtime/events_indexable.jsonl` | 427 | Primary event index |
| 2 | `corpus/runtime/synthesis_indexable.jsonl` | 101 | Primary synthesis index |
| 3 | `corpus/events.jsonl` | 434 | Enrichment source (rich schema) |
| 4 | `corpus/sources.jsonl` | 104 | Citation provenance |
| 5 | `evaluation/qa_benchmark.jsonl` | 48 | QA benchmark with gold answers |
| 6 | `evaluation/retrieval_queries.jsonl` | 48 | Retrieval evaluation |
| 7 | `evaluation/hard_negatives.jsonl` | 98 | Hard negative pairs |

---

## 3. Schema Hiện Tại (Event Runtime — Tóm Tắt)

```json
{
  "doc_id": "EVT_0001",
  "doc_source": "event",
  "doc_kind": "campaign",
  "title": "Liên quân Pháp – Tây Ban Nha tấn công Đà Nẵng",
  "summary": "Ngày 1-9-1858, liên quân Pháp và Tây Ban Nha...",
  "text_for_embedding": "[TIÊU ĐỀ] ... [LOẠI] ... [THỜI GIAN] ... [MÔ TẢ] ...",
  "year": 1858,
  "end_year": null,
  "period_label": "French conquest of Vietnam",
  "doc_type": "campaign",
  "event_status": "actual",
  "verification_status": "verified",
  "significance_level": "major",
  "person_ids": ["PER_0245"],
  "people_labels": ["Rigault de Genouilly"],
  "place_ids": ["PLC_0215"],
  "place_labels": ["Đà Nẵng"],
  "source_ids": ["SRC_0001"],
  "canonical": true
}
```

---

## 4. Retrieval Pipeline Summary

```
User Query
  → Scope Guard (OOS/clarification detection)
  → Query Router (intent classification + QueryFrame)
  → Retrieval Orchestrator
    → Event Lane: eventBM25 + eventVectorStore
    → Synthesis Lane: synthesisBM25 + synthesisVectorStore
    → Hybrid fusion (α=0.6 vector, 0.4 BM25) or RRF
  → Reranker + Hard-Negative Guard
  → Evidence Selector (primary/supporting/contrast roles)
  → Context Builder (context bundle + citation plan)
  → Answer Generator (GPT-5.4) or Fallback (template)
  → Answer Verifier (deterministic) → Citation Enricher → Output Cleaner
  → ChatResponse {answer, explanation, citations, confidence, related_events}
```

---

## 5. Eval/Benchmark Summary

- **48 QA questions** with gold answers (easy/medium/hard)
- **48 retrieval queries** with target record IDs
- **98 hard negative pairs** for confusion testing
- **115 blind generalization questions** (unseen test set)
- **14 local demo questions** with expected targets and modes
- **10+ patches** of quality hardening (9A through 10C)

---

## 6. Data Quality Issues

1. **60% events lack source_ids** (258/427 unverified)
2. **Verification gap:** only 18% verified, 22% reviewed
3. **1930–1945 coverage:** 35 events exist but some topics are thin
4. **No duplicate titles** — clean data
5. **All docs have content** — no title-only risk

---

## 7. Integration Recommendation

- **Schema:** Keep existing + add optional fields (pack_id, candidate_status)
- **Flow:** candidates → dedup → staging → eval → merge to runtime
- **Staging:** YES, use separate staging before runtime merge
- **Dedup:** Match by title+year+doc_type, merge source_ids
- **Priority:** Fill gaps first (HNTW 6-7, phong trào dân chủ, nạn đói chi tiết)

---

## 8. Report Files Đã Tạo

| # | File | Content |
|---|------|---------|
| 1 | `reports/PROJECT_TREE_SUMMARY.md` | Cây thư mục rút gọn |
| 2 | `reports/CURRENT_DATA_INVENTORY.md` | Inventory tất cả data files |
| 3 | `reports/current-data-inventory.json` | JSON inventory |
| 4 | `reports/CORPUS_SCHEMA_AUDIT.md` | Schema analysis |
| 5 | `reports/corpus-schema-audit.json` | JSON schema data |
| 6 | `reports/DATA_PIPELINE_AUDIT.md` | Pipeline/data flow |
| 7 | `reports/data-pipeline-audit.json` | JSON pipeline data |
| 8 | `reports/RETRIEVAL_PIPELINE_AUDIT.md` | Retrieval code analysis |
| 9 | `reports/retrieval-pipeline-audit.json` | JSON retrieval data |
| 10 | `reports/BENCHMARK_EVAL_AUDIT.md` | Benchmark/eval analysis |
| 11 | `reports/benchmark-eval-audit.json` | JSON benchmark data |
| 12 | `reports/CURRENT_DATA_QUALITY_AUDIT.md` | Data quality analysis |
| 13 | `reports/current-data-quality-audit.json` | JSON quality data |
| 14 | `reports/DATA_PACK_1930_1945_INTEGRATION_ANALYSIS.md` | Integration plan |
| 15 | `reports/data-pack-1930-1945-integration-analysis.json` | JSON integration data |
| 16 | `reports/CLEAN_SUBMISSION_PLAN.md` | Submission roadmap |
| 17 | `reports/CHATGPT_HANDOFF_BUNDLE.md` | This file |
| 18 | `reports/chatgpt-handoff-bundle.json` | JSON handoff data |

---

## 9. Files Gốc Nên Gửi Cho ChatGPT

### Gửi trước (ưu tiên cao):
1. `reports/CHATGPT_HANDOFF_BUNDLE.md` ← File này
2. `reports/CORPUS_SCHEMA_AUDIT.md`
3. `reports/DATA_PACK_1930_1945_INTEGRATION_ANALYSIS.md`
4. `reports/CURRENT_DATA_QUALITY_AUDIT.md`
5. `reports/CLEAN_SUBMISSION_PLAN.md`

### Gửi nếu cần chi tiết:
6. `corpus/runtime/events_indexable.jsonl` (sample 10 records)
7. `corpus/sources.jsonl` (sample 10 records)
8. `evaluation/qa_benchmark.jsonl` (full 48 questions)
9. `src/shared/types.ts` (TypeScript interfaces)
10. `src/ingestion/data-loader.ts` (data loading code)

### Gửi nếu cần code:
11. `src/retrieval/bm25-index.ts`
12. `src/retrieval/hybrid-search.ts`
13. `src/generation/answer-generator.ts`
14. `src/routing/query-router.ts`

---

## 10. Câu Hỏi Cần ChatGPT Trả Lời Tiếp

### Q1: DATA_PACK_1930_1945 Template Design
> Nên thiết kế data pack mẫu cho 1930–1945 thế nào? Cần bao nhiêu events, synthesis, sources? Chủ đề nào phải có? Format file nào?

### Q2: Schema Mapping
> Với schema hiện tại (xem CORPUS_SCHEMA_AUDIT.md), khi tôi có candidate data từ phân tích machine tables, cần transform field nào? text_for_embedding nên generate thế nào?

### Q3: Normalize/Import/Eval Patch
> Nên viết patch nào để: (a) validate candidate data, (b) dedup với existing, (c) transform schema, (d) generate staging, (e) eval staging, (f) merge to runtime?

### Q4: Staging Corpus
> Có nên tạo staging corpus riêng hay merge trực tiếp? Nếu staging, cần eval gì trước khi merge?

### Q5: Template cho Data Packs Khác
> Cấu trúc data pack nào làm mẫu cho DATA_PACK_1945_1954 và DATA_PACK_1954_1975? Có khác gì so với 1930–1945?

### Q6: Benchmark Expansion
> Cần tạo bao nhiêu QA questions cho mỗi data pack mới? Format nào? Có nên tạo hard negatives cross-pack?

### Q7: Embedding Strategy
> Khi thêm data mới, có cần regenerate toàn bộ embeddings hay chỉ append? Cost estimate?
