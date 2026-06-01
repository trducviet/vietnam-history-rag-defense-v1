# Stage21 Final Defense Package and Screenshot QA Plan

## Objective

Package the promoted Stage20G5 runtime for controlled thesis defense use, capture visible proof from the running local/no-cloud demo, and leave a clear evidence trail without altering corpus, index, retrieval, or answer behavior.

## Authoritative Baseline

- Default profile: `stage20g2_candidate` for both public modes.
- Primary defense endpoint: `POST /api/local-hybrid-chat`.
- Optional cloud endpoint: `POST /api/9router-fast-chat`.
- Stage20G5 local gate: `79` cases, average/min `10.0 / 10.0`, issue count `0`, cloud calls `0`.
- Stage20G5 cloud gate: `32` cases, average/min `10.0 / 10.0`, issue count `0`, LLM/API calls `32 / 32`, embedding calls `0`.

## Execution Phases

1. Read Stage20G5 report, final runbook, endpoint map, and claim boundary.
2. Remove stale defense-facing labels from static UI copy only; do not change runtime logic.
3. Confirm the running local endpoint returns `stage20g2_candidate` through `persistent_service` with cloud calls `0`.
4. Use headless local Chrome to capture the final local view on desktop and mobile.
5. Exercise representative local-only states: timeline with citations, invalid-date guard, OOS guard, and exact-date source card.
6. Index screenshots and raw runtime captures, then build the defense demo script and metrics sheet.
7. Audit no-cloud/no-secret boundaries and write the Stage21 report and manifest.

## Screenshot Matrix

| Capture | Viewport | Demonstrates |
|---|---:|---|
| Local home | 1440 x 1080 | Current Stage20G5 badges, default mode, gate metrics |
| Timeline answer | 1440 x 1080 | Cited timeline response, source cards, RAG details |
| Invalid date | 1440 x 1080 | Early date guard without retrieval/cloud calls |
| Out of scope | 1440 x 1080 | Early OOS guard without retrieval/cloud calls |
| Exact date mobile | 390 x 844 | Mobile source-card panel for 30/4/1975 |

## Governance Rules

- Screenshot requests use `local_no_cloud` only.
- No 9Router/cloud call is executed in this capture pass.
- No corpus, source, FAISS index, or embedding file is modified.
- Stage20G5 cloud metrics are cited as existing evidence only.
- Images and raw captures are presentation evidence, not universal correctness certification.

## Acceptance Criteria

- Five screenshots exist and are visually readable.
- Runtime capture contains four representative local queries with no runtime error.
- Every local capture reports zero cloud API, LLM, and embedding calls.
- Visible UI text no longer displays stale Stage15G/default-latency claims.
- Defense package, claim boundary, governance audit, report, and manifest exist.
