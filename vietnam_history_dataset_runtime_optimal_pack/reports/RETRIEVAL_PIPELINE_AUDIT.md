# RETRIEVAL PIPELINE AUDIT

> **Audit Date:** 2026-05-17T03:36+07:00 | **Mode:** READ-ONLY

---

## 1. BM25 (Lexical Retrieval)

### Implementation
- **File:** `src/retrieval/bm25-index.ts` (187 lines)
- **Algorithm:** Okapi BM25 with k1=1.2, b=0.75
- **Tokenizer:** `BaselineTokenizer` — lowercase → NFKC normalize → strip punctuation → whitespace split
- **Field indexed:** `text_for_embedding` (structured block with [TIÊU ĐỀ], [LOẠI], [THỜI GIAN], etc.)
- **NOT separately indexing:** title, summary, aliases, keywords (all folded into text_for_embedding)
- **Metadata filter support:** doc_source, doc_type, period_label, event_status, verification_status, canonical_only, year_min/year_max
- **Canonical enforcement:** ✅ Always filters canonical_only=true

### Dual Index Architecture
- **Event BM25:** Built from `canonicalEvents` (427 docs)
- **Synthesis BM25:** Built from `canonicalSynthesis` (101 docs)
- **NEVER uses mixed index** — lane separation enforced by retrieval-orchestrator.ts

---

## 2. Vector Retrieval

### Implementation
- **Files:**
  - `src/shared/vector-store.ts` — InMemoryVectorStore (cosine similarity)
  - `src/retrieval/vector-cache-loader.ts` — Loads pre-built caches
  - `src/retrieval/query-embedding-cache.ts` — Cached query embeddings
  - `src/retrieval/hybrid-search.ts` — Hybrid BM25+vector fusion
  - `src/ingestion/embedding-generator.ts` — Generates embeddings (API required)

### Embeddings
- **Model:** `text-embedding-3-large` (3072 dimensions)
- **Storage:** JSON files in `cache/` directory
- **Event cache:** `cache/event_embeddings_10b.json` (~26 MB, 427 vectors)
- **Synthesis cache:** `cache/synthesis_embeddings_10b.json` (~6 MB, 101 vectors)
- **Query cache:** `cache/query_embeddings_10b.json` (~607 KB, for eval queries)
- **API key required:** Only for initial generation. Runtime loads from cache. **NEVER calls API** during cache-loaded retrieval.

### Vector Search
- **InMemoryVectorStore:** Brute-force cosine similarity search
- **Metadata filter:** Same as BM25 — canonical_only, doc_source, etc.
- **Fallback:** If vector store is null, falls back to BM25-only

---

## 3. Hybrid Search

### Implementation
- **File:** `src/retrieval/hybrid-search.ts` (172 lines)
- **Formula:** `combined = α × norm(vector_score) + (1−α) × norm(bm25_score)`
- **Default α:** 0.6 (configurable via `HYBRID_VECTOR_WEIGHT` env var)
- **Score normalization:** Min-max to [0, 1]
- **Candidate expansion:** Fetches `topK × 3` from each source for better fusion
- **Canonical enforcement:** ✅ Double-checked at fusion level
- **BM25-only fallback:** Available via `bm25OnlySearch()` when vector store is null

### RRF Fusion (Advanced)
- **File:** `src/retrieval/rrf-fusion.ts` (233 lines)
- **Algorithm:** Reciprocal Rank Fusion with k=60
- **Features:**
  - 4-lane fusion: bm25_event, bm25_synthesis, vector_event, vector_synthesis
  - Lane weights: configurable (default all 1.0)
  - BM25 event preservation: top-N BM25 event results guaranteed in final output
  - Event-primary boost: +0.003 for direct event/fact queries
  - Vietnamese query pattern detection for direct event queries
  - Diagnostic annotations per candidate

---

## 4. Retrieval Orchestrator

### Implementation
- **File:** `src/retrieval/retrieval-orchestrator.ts` (135 lines)
- **Dual Index Config:** { eventBM25, synthesisBM25, eventVectorStore, synthesisVectorStore }
- **Lane routing:** Based on `routing.target_indexes` from query router
  - `['event']` → Event lane only
  - `['synthesis']` → Synthesis lane only
  - `['event', 'synthesis']` → Both lanes, merge results
- **Per-lane topK:** `ceil(topK × 1.5)` for better merge quality
- **Merge strategy:** Sort all results by combined_score, take topK
- **Fallback:** If target_indexes is empty, search both lanes with warning

---

## 5. Evidence Selection

### Implementation
- **File:** `src/evidence/evidence-selector.ts` (42KB)
- **Roles:** primary, supporting, contrast, excluded
- **Uses:** QueryFrame from query-frame-builder.ts
- **Focus precision:** `src/evidence/focus-precision.ts` (33KB) for focus-aware scoring
- **Output:** EvidenceSelection with ordered items and diagnostics

---

## 6. Reranking

### Implementation
- **File:** `src/reranking/reranker.ts` (4.7KB)
- **File:** `src/reranking/hard-negative-guard.ts` (6.3KB)
- **Hard-negative guard:** Uses benchmark hard_negative_ids to penalize confusable docs

---

## 7. Answer Policy

### OOS (Out of Scope)
- **File:** `src/routing/scope-guard.ts` (19.5KB)
- **Decisions:** in_scope, out_of_scope, needs_clarification
- **Vietnamese pattern matching** for scope detection
- **Integrated at pipeline start** before retrieval

### Capability Boundary
- **File:** `src/policy/capability-classifier.ts` (20.5KB)
- **File:** `src/policy/answer-policy.ts` (5KB)
- **Decisions:** ANSWER, REFUSE_OOS, CLARIFY, CAUTION_PARTIAL, CORPUS_GAP

### Metadata Leak Guard
- **File:** `src/utils/answer-cleaner.ts` (32.5KB)
- **Purpose:** Strip metadata tags ([TIÊU ĐỀ], [LOẠI], etc.) from final answers
- **Applied as LAST step** before returning ChatResponse

---

## 8. Citation Rendering

### Citation Enricher
- **File:** `src/generation/citation-enricher.ts` (164 lines)
- **Process:**
  1. LLM generates citations with record_id/title/relevance
  2. enrichCitations() fills missing title from dataset
  3. Resolves source_ids → SourceDocument objects from sources.jsonl
  4. Attaches doc_source, doc_type, year to citation
- **Fallback:** buildFallbackCitationsFromContext() when LLM doesn't provide citations
- **Citation plan:** Respects citation_plan from context builder when available

### Citation Fields in ChatResponse
```typescript
interface Citation {
  record_id: string;   // EVT_NNNN or SYN_*
  title: string;       // Document title
  relevance: string;   // "primary" | "supporting" | "contrast" | "background"
  doc_source?: string; // "event" | "synthesis"
  doc_type?: string;   // campaign, treaty, etc.
  year?: number;
  source_ids?: string[];     // SRC_NNNN references
  sources?: SourceDocument[]; // Resolved source objects with URL
}
```

### UI Rendering
- **File:** `public/app.js` (21.7KB)
- **Displays:** Citations panel with record_id, title, relevance
- **Sources:** Shows publisher, URL if available from SourceDocument
- **Confidence badge:** Displays confidence level (high/medium/low)
- **Related events panel:** Shows linked events from answer

---

## 9. Answer Object Schema

```typescript
interface ChatResponse {
  answer: string;             // Direct answer (1-3 sentences)
  explanation: string;        // Detailed explanation (2-5 sentences)
  citations: Citation[];      // Document citations with provenance
  confidence: ConfidenceLevel;  // "high" | "medium" | "low"
  confidence_details: ConfidenceSignals;  // Retrieval gap, verified ratio, etc.
  related_events: { record_id: string; title: string }[];
  _debugTrace?: { ... };      // Optional debug info (not in production)
  _capabilityDecision?: CapabilityDecision;  // Patch 9I
}
```
