# BENCHMARK / EVAL AUDIT

> **Audit Date:** 2026-05-17T03:36+07:00 | **Mode:** READ-ONLY

---

## 1. Benchmark Files

| File | Path | Records | Period | Used By Script |
|------|------|---------|--------|----------------|
| qa_benchmark.jsonl | evaluation/qa_benchmark.jsonl | 48 | 1858–2000 | run-qa-benchmark.ts |
| retrieval_queries.jsonl | evaluation/retrieval_queries.jsonl | 48 | 1858–2000 | run-retrieval-eval.ts |
| hard_negatives.jsonl | evaluation/hard_negatives.jsonl | 98 | 1858–2000 | run-hard-negative-check.ts |

### QA Benchmark Details
- **48 questions** with gold_answer, expected_record_ids, hard_negative_ids
- **Question types:** event_identification, treaty_lookup, actor_date_lookup, campaign_identification, explanation, comparison, timeline, cause_effect, multi_hop, etc.
- **Difficulty:** easy, medium, hard
- **Gold answers:** Vietnamese text answers for each question

### Retrieval Queries Details
- **48 queries** with target_record_ids and acceptable_record_ids
- **Same query_ids as QA benchmark** (Q_0001 – Q_0048)
- **Used for:** Retrieval precision/recall evaluation

### Hard Negatives Details
- **98 pairs** mapping queries to confusable documents
- **Purpose:** Test system's ability to distinguish similar events

---

## 2. Demo Question Sets

### demo_questions_local.json
- **Path:** `demo/demo_questions_local.json`
- **Questions:** 14
- **Categories:**
  - `primary_demo` (9): Stable cached hybrid questions for presentation
  - `gate_only` (1): Verification-only, not primary presentation
  - `fallback` (1): BM25 fallback test (uncached)
  - `policy_guard` (2): OOS and clarification guard tests
  - `comparison` (1): Comparison caution test
- **Each question has:** expected_targets, expected_mode (hybrid/bm25_only/policy_guard), expected_answer_contains
- **Hybrid questions use cached embeddings** from query_embeddings_10b.json

### public_demo_questions.json
- **Path:** `demo/public_demo_questions.json`
- **Size:** 7.5KB — Expanded public demo set

### demo_question_set_final-9h.json
- **Path:** `reports/demo-question-set-final-9h.json`
- **Size:** 9.7KB — Final curated demo set from Patch 9H

---

## 3. Blind/Generalization Tests

### blind_generalization_questions_v1.jsonl
- **Path:** `blind_generalization_questions_v1.jsonl`
- **Questions:** 115
- **Purpose:** Blind generalization evaluation — tests system on unseen questions
- **Includes:** OOS questions, clarification tests, adversarial queries

### capability_boundary_questions_9i.jsonl
- **Path:** `capability_boundary_questions_9i.jsonl`
- **Size:** 64KB
- **Purpose:** Capability boundary testing (Patch 9I)

---

## 4. Eval Scripts

| Script | Input | Output | Metric | Calls API |
|--------|-------|--------|--------|-----------|
| `run-retrieval-eval.ts` | retrieval_queries.jsonl | retrieval eval report | Hit@K, MRR | ❌ |
| `run-qa-benchmark.ts` | qa_benchmark.jsonl | QA eval report | Answer quality | ✅ |
| `run-hard-negative-check.ts` | hard_negatives.jsonl | hard-neg report | Confusion rate | ❌ |
| `run-answer-quality-eval.ts` | Various | answer quality report | Various | ✅ |
| `run-robustness-eval.ts` | Built-in cases | robustness report | Pass/fail | ❌ |
| `run-blind-generalization-eval.ts` | blind_*.jsonl | blind eval report | Various | ❌ |
| `generate-final-evaluation-report.ts` | All results | final report | Aggregate | ❌ |
| `check-capability-boundary-9i.ts` | cap_boundary_*.jsonl | cap boundary report | Various | ❌ |
| `check-demo-readiness-9g*.ts` | demo questions | demo readiness report | Pass/fail | ❌ |
| `check-hybrid-retrieval-10c.ts` | Various | hybrid report | Retrieval quality | ❌ |
| `check-local-demo-e2e*.ts` | demo questions | e2e report | Pass/fail | ❌ |
| `triage-blind-generalization-results.ts` | blind results | triage report | Categorization | ❌ |

---

## 5. Existing Reports Summary

### Latest Important Reports
| Report | Purpose | Key Results |
|--------|---------|-------------|
| FINAL_EVALUATION_REPORT.md | Overall eval summary | Aggregate metrics |
| DEMO_READINESS_9G_R3_REPORT.md | Demo readiness gate | Latest demo gate check |
| BLIND_GENERALIZATION_REPORT.md | Blind eval results | 115 questions analyzed |
| BLIND_TRIAGE_9A_REPORT.md | Triage of 45 flagged questions | Root cause categorization |
| CAPABILITY_BOUNDARY_9I_R_REPORT.md | Capability boundary | Edge case handling |
| HYBRID_RETRIEVAL_10C_R_REPORT.md | Hybrid retrieval quality | BM25 vs hybrid comparison |
| VECTOR_RETRIEVAL_DIAGNOSTIC_REPORT.md | Vector diagnostics | Detailed vector analysis |
| LOCAL_DEMO_E2E_R_REPORT.md | Local demo E2E | End-to-end demo test |

### Report Patches Timeline
- **Phase 8:** Baseline lock, autofix series (8B–8Y)
- **Patch 9A–9I:** Blind triage, output cleanliness, two-sided coverage, OOS guard, evidence routing, confidence calibration, demo readiness, final gate, capability boundary
- **Patch 10A–10C:** Architecture audit, vector index, hybrid retrieval
- **Local Demo:** Dedicated local demo patches

### Key Known Limitations (from reports)
1. Some comparison questions lack two-sided evidence
2. 60% of events lack source_ids (citation gap)
3. Some hybrid queries fall back to BM25 when query embedding not cached
4. Metadata leak occasional in fallback mode (mitigated by answer-cleaner)
