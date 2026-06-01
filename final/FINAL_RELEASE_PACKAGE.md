# Final Release Package

## Purpose

`release/vietnam-history-rag-defense-v1/` is the clean runnable package for
slide rehearsal and final demonstration preparation. It is separate from the
research workspace: historical artifacts remain available for audit, but are
not required in the packaged runtime.

## Package Runtime

- Canonical profile: `stage20g2_candidate`
- Visible UI baseline: Stage21B
- Local/no-cloud endpoint: `POST /api/local-hybrid-chat`
- Optional cloud endpoint: `POST /api/9router-fast-chat`
- Release-only flag: `RAG_RELEASE_PROFILE_ONLY=true`
- Default API retrieval: local Stage20G2 index; cloud embedding disabled.

## Included

- Current app source and user-facing static assets.
- Persistent service plus the Stage20G2 render dependency chain.
- Stage20G2 corpus and local FAISS/cache files.
- Compatibility dataset loaded during Express startup.
- Current promotion, UI and screenshot evidence.
- Sanitized `.env.example` only.

## Excluded

- Real `.env` files and provider secrets.
- `node_modules`, stale `dist`, transient logs, backups.
- Historical candidate data folders and raw benchmark outputs not required to
  operate or present the final runtime.

## Cleanup Rule

Do not delete historical workspace artifacts merely because they are absent
from the release package. Physical archive/delete actions require a separate
approved cleanup pass after isolated package QA and checksum publication.

## Stage22A Acceptance

- Release-only service health publishes only `stage20g2_candidate`.
- Packaged web health reports `persistent-stage20g2-local-hybrid`, with local
  retrieval and FAISS ready against 1049 canonical records.
- Local isolated smoke returned evidence with all cloud counters equal to zero.
- Optional API smoke retained local retrieval and called 9Router only for final
  answer generation.
- The package secret scan accepted a placeholder-only `.env.example` and found
  no shipped `.env` or bearer/API-key value.

## Operating Warnings

- Start the service and run warmup before a live demonstration; model/index
  initialization is visible on a cold package start.
- API-assisted answer generation is optional and can be several seconds slower
  than the local template/retrieval path, depending on provider latency.
