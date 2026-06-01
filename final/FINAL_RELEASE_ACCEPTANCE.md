# Final Release Acceptance

## Accepted Package

- Package: `release/vietnam-history-rag-defense-v1/`
- Canonical runtime profile: `stage20g2_candidate`
- User-facing web baseline: Stage21B
- Package QA stage: `DATA_PACKS_STAGE_22A_FINAL_RELEASE_PACKAGE_AND_SAFE_ARCHIVE_PREP`

## Isolated Runtime Verification

- The release service runs with `RAG_RELEASE_PROFILE_ONLY=true`.
- `/health` exposes only `stage20g2_candidate` as an available data profile.
- `/api/web-demo-health` reports `persistent-stage20g2-local-hybrid` and 1049
  indexed canonical records.
- Local smoke uses BM25, local embedding, FAISS and RRF, with cloud counters
  remaining zero.
- API-assisted smoke uses the same local retrieval index and an explicit
  9Router final-generation call; it must not be described as no-cloud.

## Distribution Verification

- A placeholder-only `.env.example` is included.
- Real `.env`, `node_modules`, stale `dist`, generated Python bytecode and
  transient logs are excluded from the release payload.
- SHA-256 checksums are published in `manifests/sha256_checksums.json`.

## Conditions

- Install dependencies with `npm ci` after extraction.
- Warm the runtime before a presentation.
- Preserve historical workspace files until a later archive/delete approval.
