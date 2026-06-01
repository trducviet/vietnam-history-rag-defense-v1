# CORPUS SCHEMA AUDIT

> **Audit Date:** 2026-05-17T03:36+07:00 | **Mode:** READ-ONLY

---

## 1. Event Schema (events_indexable.jsonl — Runtime)

### Required Fields (always present)
| Field | Type | Example | Used by Code |
|-------|------|---------|--------------|
| doc_id | string | "EVT_0001" | ✅ BM25, vector, context, citation |
| doc_source | "event" | "event" | ✅ Routing, lane separation |
| doc_kind | string | "campaign" | ✅ Semantic features |
| title | string | "Liên quân Pháp…" | ✅ BM25 (via text_for_embedding), citation, UI |
| summary | string | "Ngày 1-9-1858…" | ✅ Fallback answer, context |
| text_for_embedding | string | "[TIÊU ĐỀ]…" | ✅ BM25 tokenization, embedding input |
| year | number\|null | 1858 | ✅ Metadata filter, year routing |
| end_year | number\|null | null | ✅ Metadata |
| period_id | number\|null | 1 | Metadata only |
| period_label | string\|null | "French conquest…" | ✅ Metadata filter |
| doc_type | string | "campaign" | ✅ BM25 metadata, semantic taxonomy |
| event_status | string | "actual" | ✅ Planned_not_executed guard |
| verification_status | "verified"\|"reviewed"\|"unverified" | "verified" | ✅ Confidence scoring |
| significance_level | string | "major" | Semantic features |
| person_ids | string[] | ["PER_0245"] | Entity links |
| people_labels | string[] | ["Rigault…"] | Context display |
| place_ids | string[] | ["PLC_0215"] | Entity links |
| place_labels | string[] | ["Đà Nẵng"] | Context display |
| organization_ids | string[] | [] | Entity links |
| organization_labels | string[] | [] | Context display |
| rag_cluster | string\|null | null | Dedup/cluster |
| related_event_ids | string[] | [] | Context |
| source_ids | string[] | ["SRC_0001"] | ✅ Citation enrichment |
| canonical | boolean | true | ✅ Canonical enforcement |

### Optional/Enriched Fields (attached at load time from events.jsonl)
| Field | Type | Source | Used by Code |
|-------|------|--------|--------------|
| retrieval_keywords_vi | string[] | retrieval.keywords_vi | Semantic features |
| aliases | string[] | retrieval.aliases | Query matching |
| hard_negative_ids | string[] | retrieval.hard_negative_ids | Hard-neg guard |
| related_record_ids | string[] | retrieval.related_record_ids | Context |
| benchmark_role | string | benchmark.benchmark_role | Eval |
| benchmark_target_query_ids | string[] | benchmark.target_query_ids | Eval |
| classification | object | classification.* | Semantic features |
| semantic_features | SemanticFeatures | Computed at load | ✅ Evidence selector |

---

## 2. Synthesis Schema (synthesis_indexable.jsonl — Runtime)

### Fields
Same base fields as Event PLUS:

| Field | Type | Notes |
|-------|------|-------|
| doc_id | string | "SYN_PERIOD_002", "SYN_PERSON_001", etc. |
| doc_source | "synthesis" | Always "synthesis" |
| doc_kind | string | "period_overview", "person_profile", "comparison_note", etc. |
| linked_event_ids | string[] | EVT IDs this synthesis references |
| linked_people_labels | string[] | People mentioned |
| linked_place_labels | string[] | Places mentioned |
| linked_organization_labels | string[] | Organizations |
| focus_question_examples | string[] | Example queries for this doc |
| retrieval.keywords_vi | string[] | Vietnamese keywords |
| retrieval.keywords_en | string[] | English keywords |
| retrieval.aliases | string[] | Alternative names |
| retrieval.embedding_text | string | Custom embedding text |
| evidence.source_ids | string[] | Source provenance |
| evidence.citation_texts | string[] | Human-readable citations |
| evidence.verification_status | string | Verification level |
| evidence.derivation_note | string | How evidence was compiled |
| quality.gold_readiness | string | "candidate_after_source_check" |
| quality.needs_manual_review | boolean | Review flag |
| recommended_question_types | string[] | Best question types for this doc |

---

## 3. Base Corpus Schema (events.jsonl — Enrichment)

Rich nested schema with:
- `record_id` (maps to doc_id)
- `time{}` — start_date, end_date, display_date, year, end_year, time_precision
- `historical_context{}` — period_id, period_label, era_label_vi, century, decade
- `classification{}` — category_l1/l2/l3, significance_level, sensitivity_level
- `actors{}` — people_ids/labels, organization_ids/labels
- `places{}` — place_ids/labels, primary_place_id, geo_scope
- `retrieval{}` — keywords_vi/en, aliases, rag_cluster, hard_negative_ids, related_record_ids, embedding_text, indexing_hint
- `evidence{}` — source_ids, citation_texts, evidence_spans, verification_status, confidence_score, source_collection_status, provenance_note
- `quality{}` — quality_flags, needs_manual_review, review_priority, gold_readiness, quality_score_note
- `benchmark{}` — target/acceptable/hard_negative query IDs, benchmark_role
- `audit{}` — created_at, updated_at, created_by, updated_by
- `legacy{}` — legacy IDs and metadata

---

## 4. Source Schema (sources.jsonl)

| Field | Type | Required |
|-------|------|----------|
| source_id | string | ✅ |
| title | string | ✅ |
| publisher | string | Optional |
| source_type | string | Optional (encyclopedia_article, biography_article, etc.) |
| language | string | Optional |
| reliability_level | string | Optional (high, medium, low) |
| url | string | Optional |
| scope_note | string | Optional |

---

## 5. Evaluation Schemas

### qa_benchmark.jsonl
| Field | Type | Required |
|-------|------|----------|
| query_id | string (Q_NNNN) | ✅ |
| question | string | ✅ |
| question_type | string | ✅ |
| difficulty | "easy"\|"medium"\|"hard" | ✅ |
| expected_record_ids | string[] | ✅ |
| acceptable_record_ids | string[] | ✅ |
| hard_negative_ids | string[] | ✅ |
| gold_answer | string | ✅ |
| language | string | ✅ |
| notes | string | ✅ |

### retrieval_queries.jsonl
Same as qa_benchmark but uses `query` instead of `question`, `target_record_ids` instead of `expected_record_ids`.

### hard_negatives.jsonl
| Field | Type |
|-------|------|
| query_id | string |
| anchor_record_ids | string[] |
| negative_record_id | string |
| reason | string |
| question | string |

---

## 6. Schema Quality Assessment

### ID Systems
- **Events:** `doc_id` in runtime (EVT_NNNN), `record_id` in full corpus
- **Synthesis:** `doc_id` (SYN_* format)
- **Sources:** `source_id` (SRC_NNNN)
- **Entities:** `entity_id` (PER_NNNN, PLC_NNNN, ORG_NNNN)
- **Queries:** `query_id` (Q_NNNN)
- ⚠️ Events use `doc_id` in runtime but `record_id` in full corpus — data-loader maps them correctly.

### Content Quality
- ✅ All 427 events have title AND summary — no title-only docs
- ✅ All events have text_for_embedding with structured blocks ([TIÊU ĐỀ], [LOẠI], [THỜI GIAN], etc.)
- ⚠️ 258/427 events have NO source_ids (unverified) — 60% without citation
- ✅ No duplicate titles found
- ✅ Verification distribution: verified=77, reviewed=92, unverified=258

### Schema Cleanliness
- ✅ Schema is clean — no event/synthesis/entity type confusion
- ✅ doc_source field clearly separates "event" from "synthesis"
- ✅ doc_type field provides sub-type classification
- ⚠️ Full corpus schema is complex (deeply nested) but code handles it via enrichment layer
- ✅ Schema validation is implicit through TypeScript interfaces (types.ts)

### Risks
- ⚠️ **Title-only answer risk:** LOW — all docs have rich text_for_embedding
- ⚠️ **Citation gap:** HIGH — 60% events lack source_ids → fallback to "unverified"
- ⚠️ **Duplicate risk:** LOW — no duplicate titles, canonical enforcement prevents duplicates
- ⚠️ **Type confusion risk:** LOW — doc_source and doc_type are consistent
