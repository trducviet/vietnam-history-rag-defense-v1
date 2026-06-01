# Su Viet - Vietnam History RAG Chatbot Release

This folder is the clean defense/demo package. It contains the current web
experience, the canonical `stage20g2_candidate` runtime data and index, and a
small evidence set. Historical repair stages and raw experiment folders are
deliberately excluded.

## Final Runtime

- Local/no-cloud endpoint: `POST /api/local-hybrid-chat`
- Optional cloud answer endpoint: `POST /api/9router-fast-chat`
- Health endpoint: `GET /api/web-demo-health`
- Final data profile: `stage20g2_candidate`
- Retrieval for both current UI modes: local BM25 + local embedding + local FAISS + RRF
- Cloud mode: local retrieval followed by 9Router answer generation; it is not no-cloud.

## Run

1. Ensure Python dependencies, Node.js and the local embedding model dependencies
   already used by the project are available.
2. For local answer generation, start Ollama and the configured local model.
3. In `vietnam-history-chatbot/`, copy `.env.example` to `.env`; keep the
   9Router placeholder blank or replace it only on your local machine.
4. Install frontend/backend dependencies with `npm ci`.
5. Start the runtime service: `npm run rag:service`.
6. In another terminal, start the web app: `npm run dev`.
7. Open `http://localhost:3000/`.

## Boundaries

- Use `Tra cuu` / `/api/local-hybrid-chat` for the no-cloud thesis claim.
- Do not use `/api/demo-chat` or `/api/chat` for the final presentation.
- Never distribute `.env` or a real 9Router key.
- This is a controlled academic demo package, not a production deployment.

See `final/FINAL_RELEASE_SYSTEM_STATE.md` and
`final/FINAL_RELEASE_DEMO_RUNBOOK.md` for the audited package details.

## Acceptance Boundary

- `RAG_RELEASE_PROFILE_ONLY=true` loads only the promoted Stage20G2 profile.
- The local endpoint has been smoke-tested with zero cloud calls.
- The API-assisted endpoint has been smoke-tested with local retrieval and one
  explicit cloud answer-generation call.
- Run warmup before presenting; a clean process must initialize local retrieval
  resources before warm responses are observed.
