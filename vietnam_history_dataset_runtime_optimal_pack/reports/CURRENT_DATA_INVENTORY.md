# CURRENT DATA INVENTORY

> **Audit Date:** 2026-05-17T03:36+07:00 | **Mode:** READ-ONLY

---

## 1. Runtime Corpus Files (Source of Truth for Indexing)

### events_indexable.jsonl
- **Path:** `corpus/runtime/events_indexable.jsonl`
- **Size:** 981 KB | **Records:** 427 | **Type:** JSONL
- **doc_type distribution:** event (114), campaign (99), battle (46), institution_founding (34), treaty (30), conference (24), reform (23), program (15), process (14), law (11), election (5), uprising (4), leadership_change (3), crisis (2), policy (2), agreement_clause (1)
- **Key fields:** doc_id, doc_source, doc_kind, title, summary, text_for_embedding, year, end_year, period_id, period_label, doc_type, event_status, verification_status, significance_level, person_ids, people_labels, place_ids, place_labels, organization_ids, organization_labels, rag_cluster, related_event_ids, source_ids, canonical
- **Has id:** ✅ doc_id (EVT_NNNN format)
- **Has title/content/summary:** ✅ title, summary, text_for_embedding
- **Has source/citation:** ✅ source_ids array
- **Has period/year:** ✅ year, end_year, period_id, period_label
- **Has aliases/entities:** Via enrichment from events.jsonl
- **Canonical:** All 427 are canonical=true
- **Importance:** 🔴 HIGH — Primary event index
- **Role:** runtime

### synthesis_indexable.jsonl
- **Path:** `corpus/runtime/synthesis_indexable.jsonl`
- **Size:** 304 KB | **Records:** 101 | **Type:** JSONL
- **doc_type distribution:** person_profile (32), timeline_summary (26), comparison_note (19), treaty_explainer (16), period_overview (8)
- **Key fields:** Same as events + linked_event_ids, linked_people_labels, linked_place_labels, focus_question_examples, retrieval (keywords_vi, keywords_en, aliases, embedding_text), evidence, quality, recommended_question_types
- **Has id:** ✅ doc_id (SYN_* format)
- **Has title/content/summary:** ✅ title, summary_short, summary_long (rich content)
- **Has source/citation:** ✅ source_ids in evidence block
- **Importance:** 🔴 HIGH — Primary synthesis index
- **Role:** runtime

### combined_runtime_hybrid.jsonl
- **Path:** `corpus/runtime/combined_runtime_hybrid.jsonl`
- **Size:** 1.3 MB | **Records:** 526 | **Type:** JSONL
- **Note:** Union of events_indexable + synthesis_indexable for single-index experiments
- **Importance:** 🟡 MEDIUM — Alternative single-index mode
- **Role:** runtime

---

## 2. Base Corpus Files (Enrichment Source)

### events.jsonl
- **Path:** `corpus/events.jsonl`
- **Size:** 2.3 MB | **Records:** 434
- **Schema:** Rich full corpus format with nested objects:
  - `record_id`, `record_version`, `record_status`, `canonical`
  - `time`: { start_date, end_date, display_date, year, end_year, time_precision }
  - `historical_context`: { period_id, period_label, era_label_vi, century, decade }
  - `classification`: { category_l1, category_l2, category_l3, significance_level, sensitivity_level }
  - `actors`: { people_ids, people_labels, organization_ids, organization_labels }
  - `places`: { place_ids, place_labels, primary_place_id, geo_scope }
  - `retrieval`: { keywords_vi, keywords_en, aliases, rag_cluster, hard_negative_ids, related_record_ids, embedding_text }
  - `evidence`: { source_ids, citation_texts, evidence_spans, verification_status, confidence_score, provenance_note }
  - `quality`: { quality_flags, needs_manual_review, gold_readiness, quality_score_note }
  - `benchmark`: { target_query_ids, acceptable_query_ids, hard_negative_query_ids, benchmark_role }
  - `audit`: { created_at, updated_at, created_by, updated_by }
  - `legacy`: { legacy_event_id, legacy_event_category, legacy_location, legacy_historical_period }
- **Importance:** 🔴 HIGH — Enrichment source for data-loader.ts
- **Role:** source/enrichment

### sources.jsonl
- **Path:** `corpus/sources.jsonl`
- **Size:** 49 KB | **Records:** 104
- **Key fields:** source_id, title, publisher, source_type, language, reliability_level, url, scope_note
- **source_type examples:** encyclopedia_article, biography_article, official_timeline, museum_article
- **Has url:** ✅
- **Importance:** 🔴 HIGH — Citation provenance
- **Role:** source

---

## 3. Synthesis Sub-files

| File | Path | Records | doc_type |
|------|------|---------|----------|
| synthesis_all.jsonl | corpus/synthesis/synthesis_all.jsonl | 100 | All synthesis types |
| comparison_notes.jsonl | corpus/synthesis/comparison_notes.jsonl | 18 | comparison_note |
| period_overviews.jsonl | corpus/synthesis/period_overviews.jsonl | 8 | period_overview |
| person_profiles.jsonl | corpus/synthesis/person_profiles.jsonl | 32 | person_profile |
| timeline_summaries.jsonl | corpus/synthesis/timeline_summaries.jsonl | 26 | timeline_summary |
| treaty_explainers.jsonl | corpus/synthesis/treaty_explainers.jsonl | 16 | treaty_explainer |

---

## 4. Link Files

### event_entity_links.jsonl
- **Path:** `links/event_entity_links.jsonl`
- **Size:** 280 KB | **Records:** 1,779
- **Key fields:** record_id, entity_id, entity_type (person/place/organization), relation_type, is_primary, link_quality
- **Importance:** 🟡 MEDIUM — Entity support layer

### synthesis_event_links.jsonl
- **Path:** `links/synthesis_event_links.jsonl`
- **Size:** 47 KB | **Records:** 521
- **Key fields:** synthesis_id, event_id, relation_type (synthesizes/profiles/explains/compares/timeline_highlight)
- **Importance:** 🟡 MEDIUM — Synthesis-event graph

---

## 5. Evaluation Files

| File | Path | Records | Purpose |
|------|------|---------|---------|
| qa_benchmark.jsonl | evaluation/qa_benchmark.jsonl | 48 | QA benchmark with gold_answer |
| retrieval_queries.jsonl | evaluation/retrieval_queries.jsonl | 48 | Retrieval evaluation |
| hard_negatives.jsonl | evaluation/hard_negatives.jsonl | 98 | Hard negative pairs |

---

## 6. Embedding Cache Files

| File | Size | Purpose |
|------|------|---------|
| cache/embeddings.event.json | 25.9 MB | Event embeddings (original) |
| cache/embeddings.synthesis.json | 6.1 MB | Synthesis embeddings (original) |
| cache/event_embeddings_10b.json | 26.0 MB | Event embeddings (Patch 10B) |
| cache/synthesis_embeddings_10b.json | 6.1 MB | Synthesis embeddings (Patch 10B) |
| cache/query_embeddings_10b.json | 607 KB | Query embeddings for eval |
| cache/diagnostic-query-embeddings.json | 2.2 MB | Diagnostic query embeddings |

---

## 7. Demo/Test Question Files

| File | Location | Records | Purpose |
|------|----------|---------|---------|
| demo_questions_local.json | demo/ | 14 | Local demo with expected targets |
| public_demo_questions.json | demo/ | varied | Public demo questions |
| demo_query_map.json | demo/ | varied | Query mapping |
| blind_generalization_questions_v1.jsonl | project root | 115 | Blind generalization test |
| capability_boundary_questions_9i.jsonl | project root | varied | Capability boundary test |

---

## 8. Year Coverage (events_indexable)

| Period | Years | Event Count |
|--------|-------|-------------|
| 1858–1884 | 27y | ~43 events |
| 1885–1929 | 45y | ~37 events |
| **1930–1945** | **16y** | **~34 events** |
| 1946–1954 | 9y | ~86 events |
| 1955–1975 | 21y | ~107 events |
| 1976–2000 | 25y | ~53 events |

**Total:** 427 runtime-indexable events covering 1858–2000.
