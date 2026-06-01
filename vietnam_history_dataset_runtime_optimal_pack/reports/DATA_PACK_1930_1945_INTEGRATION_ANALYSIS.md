# DATA_PACK_1930_1945 INTEGRATION ANALYSIS

> **Audit Date:** 2026-05-17T03:36+07:00 | **Mode:** READ-ONLY

---

## 1. Recommended Directory Structure

```
data_packs/
└── DATA_PACK_1930_1945/
    ├── manifest.json                    ← Pack metadata, version, status
    ├── README.md                        ← Pack documentation
    ├── sources/
    │   └── sources_1930_1945.jsonl       ← New source/citation records
    ├── candidates/
    │   ├── events_candidate.jsonl        ← Candidate event records
    │   ├── synthesis_candidate.jsonl     ← Candidate synthesis records
    │   ├── entities_candidate.jsonl      ← Candidate entity records (if any)
    │   └── disambiguation_rules.jsonl   ← Disambiguation rules (if needed)
    ├── staging/
    │   ├── events_staging.jsonl          ← Validated events ready for merge
    │   ├── synthesis_staging.jsonl       ← Validated synthesis ready for merge
    │   └── links_staging.jsonl           ← New links ready for merge
    ├── evaluation/
    │   ├── qa_benchmark_1930_1945.jsonl  ← New benchmark questions
    │   ├── retrieval_queries_1930_1945.jsonl
    │   └── hard_negatives_1930_1945.jsonl
    └── reports/
        ├── candidate_analysis.md         ← Candidate analysis report
        ├── dedup_report.md               ← Dedup results
        └── staging_eval.md               ← Pre-merge evaluation
```

**Rationale:** Separate `data_packs/` directory keeps pack data isolated from existing runtime corpus. The `candidates/` → `staging/` → `runtime merge` flow provides a controlled pipeline.

---

## 2. Schema Decision: Keep + Extend

### Recommendation: **Keep existing schema, add a few new fields**

Current schema is well-designed and supports the RAG pipeline. DO NOT create a completely new schema.

### New Fields to Add (backward-compatible, optional):

| Field | Type | Purpose | Breaks Old Code? |
|-------|------|---------|------------------|
| `pack_id` | string | "DATA_PACK_1930_1945" — provenance tracking | ❌ No (optional) |
| `pack_version` | string | "1.0" — version tracking | ❌ No (optional) |
| `candidate_status` | string | "import_core_candidate" / "needs_more_sources" / etc. | ❌ No (optional) |
| `import_recommendation` | string | Original import recommendation from analysis | ❌ No (optional) |
| `reliability_score` | number | 0.0–1.0 confidence in the data | ❌ No (optional) |
| `original_source_evidence` | string[] | Original source evidence used to create this record | ❌ No (optional) |

**All new fields are optional** — existing code will simply ignore them via TypeScript's structural typing.

---

## 3. Mapping: Candidate Data → Project Schema

### Event Candidates

| Input Field (from analysis) | Output Field (project schema) | Required | Transform |
|-----------------------------|-------------------------------|----------|-----------|
| id/candidate_id | doc_id | ✅ | Format as EVT_NNNN (next available) |
| title/canonical_title | title | ✅ | Direct |
| summary | summary | ✅ | Direct |
| — | text_for_embedding | ✅ | **Generate structured block** with [TIÊU ĐỀ], [LOẠI], etc. |
| year/start_year | year | ✅ | Direct |
| end_year | end_year | Optional | Direct |
| period | period_label | ✅ | Map to existing period labels |
| — | period_id | ✅ | Map to existing period IDs |
| event_type/category | doc_type | ✅ | Map to existing types (campaign, treaty, etc.) |
| — | doc_source | ✅ | Always "event" |
| — | doc_kind | ✅ | Same as doc_type or more specific |
| status/event_status | event_status | ✅ | "actual" / "planned_not_executed" |
| people/actors | person_ids, people_labels | Optional | Create PER_NNNN IDs |
| places | place_ids, place_labels | Optional | Create PLC_NNNN IDs |
| organizations | organization_ids, organization_labels | Optional | Create ORG_NNNN IDs |
| source_urls | source_ids | ✅ | Create SRC_NNNN for new sources |
| aliases | aliases | Optional | Direct |
| keywords | retrieval_keywords_vi | Optional | Direct |
| — | canonical | ✅ | true |
| — | verification_status | ✅ | Based on source quality |
| — | significance_level | ✅ | "major" / "important" / "notable" |
| — | rag_cluster | Optional | null initially |
| import_recommendation | candidate_status | Optional (new) | Direct |
| — | pack_id | Optional (new) | "DATA_PACK_1930_1945" |

### Synthesis Candidates

Same base mapping plus:
- `linked_event_ids` — Link to related event IDs
- `focus_question_examples` — Example questions
- `recommended_question_types` — Question type routing

### Source Candidates

| Input | Output | Required |
|-------|--------|----------|
| source_url | url | ✅ |
| source_title | title | ✅ |
| publisher | publisher | Optional |
| source_type | source_type | Optional |
| — | source_id | ✅ | SRC_NNNN format |
| — | reliability_level | ✅ | "high"/"medium"/"low" |
| — | language | Optional | "vi"/"en" |

### Entity/Comparison/Timeline/Disambiguation

- **Entity:** Map to entity-level records if needed, or embed in event metadata
- **Comparison:** Create synthesis records with doc_type="comparison_note"
- **Timeline:** Create synthesis records with doc_type="timeline_summary"
- **Disambiguation:** Add to entity-collision-map.ts rules (code change, not data)

---

## 4. Import Policy

### import_core_candidate
→ Create full event record in staging → merge to runtime after eval

### import_supporting_candidate
→ Create event record with lower significance_level → merge to runtime

### convert_to_synthesis
→ Create synthesis record (period_overview, timeline_summary, etc.)

### convert_to_entity
→ Create person_profile synthesis record, NOT a separate entity index

### convert_to_disambiguation_rule
→ Add rules to `entity-collision-map.ts` (code change needed)

### needs_more_sources
→ Keep in `candidates/` with `candidate_status: "needs_more_sources"`
→ Do NOT import to staging until sources are verified

### do_not_import
→ Keep source evidence in `candidates/` for reference
→ Mark `candidate_status: "rejected"` with reason

---

## 5. Dedup Policy

### Matching Criteria
1. **Exact title match** → Merge metadata from both records, keep newer source_ids
2. **Title + year match** → High confidence duplicate, merge
3. **Fuzzy title match** (aliases, normalized) + same year → Flag for review
4. **Same event, different angle** → Keep both if they cover different aspects

### Conflict Resolution
- **If old data has more sources:** Keep old, merge new aliases/keywords
- **If new data has better sources:** Update verification_status, add new source_ids
- **Always:** Append source_ids (never replace), merge aliases, keep both keyword sets
- **Provenance:** Add `pack_id` to distinguish origin

### Recommended Merge Order
1. Check dedup by title+year → flag conflicts
2. Add new source records to sources.jsonl
3. Add non-duplicate events to staging
4. Merge staging to runtime
5. Rebuild BM25 indexes
6. Regenerate embeddings (API cost)

---

## 6. Staging Policy

### Recommendation: YES, use staging corpus

**Flow:**
```
data_packs/DATA_PACK_1930_1945/candidates/
  → [validate + dedup + transform]
  → data_packs/DATA_PACK_1930_1945/staging/
  → [eval: retrieval + QA on staging]
  → [if pass] merge to corpus/runtime/
  → rebuild indexes
```

**Reasons for staging:**
1. Prevents contamination of working runtime corpus
2. Allows eval before merge
3. Allows rollback if quality is bad
4. Keeps candidate metadata for provenance

**Pre-merge eval criteria:**
- New events retrievable by BM25 on staging index
- No regression on existing QA benchmark
- No hard-negative confusion with existing events
- Citation provenance verified for key events

---

## 7. Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| Break existing benchmark | HIGH | Run full benchmark before AND after merge |
| Retrieval noise from overlapping events | MEDIUM | Dedup + rag_cluster grouping |
| Citation confusion (wrong source for wrong event) | MEDIUM | Strict source_id assignment |
| Source evidence becoming event (data type confusion) | HIGH | Validate doc_type before import |
| Comparison docs missing one side | LOW | Not applicable for single-period pack |
| Embedding cache invalidation | HIGH | Must regenerate embeddings after merge (API cost) |
| Index size increase affecting performance | LOW | 427→~470 events, minimal impact |

---

## 8. Recommended Next Patch

### PATCH DATA_PACK_STAGE_1: Create Data Pack Infrastructure

**Scope:**
1. Create `data_packs/DATA_PACK_1930_1945/` directory structure
2. Create `manifest.json` for pack metadata
3. Create transform script: `scripts/transform-data-pack.ts`
   - Input: candidate JSONL files
   - Output: staging JSONL files in project schema
   - Features: dedup check, text_for_embedding generation, ID assignment
4. Create eval script: `scripts/eval-staging-pack.ts`
   - Input: staging files + existing runtime
   - Output: retrieval eval on combined index
   - Checks: no benchmark regression, new docs retrievable
5. Create merge script: `scripts/merge-staging-to-runtime.ts`
   - Input: staging files
   - Output: updated runtime files
   - Safety: backup existing runtime before merge

**Cost:** No API calls needed for infrastructure. Embedding regeneration needed at merge time.

**Timeline:** 1–2 days for infrastructure, then populate with actual 1930–1945 data.
