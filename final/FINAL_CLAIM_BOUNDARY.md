# Final Claim Boundary

## Allowed Claims

- The project implements a local-first Vietnam History RAG demo.
- The final demo endpoint is `POST /api/local-hybrid-chat`.
- Retrieval uses BM25 + local query embedding + FAISS + RRF k=30.
- The web demo can show citations, source cards, and debug information.
- No-cloud governance passed in the latest QA capture.
- Date, insufficient-evidence, OOS, and safety guards exist for tested cases.
- A controlled local demo is supported.
- Stage20G5 promotes `stage20g2_candidate` as the tested default profile for both public demo endpoints.
- The local Stage20G5 gate executed `79` cases with issue count `0` and cloud calls `0`.
- The API-fast Stage20G5 gate executed `32` cases using 9Router final generation from retrieved context; it is explicitly cloud-backed.

## Forbidden Claims

- Production-ready.
- Never hallucinates.
- All answers are correct.
- Covers all Vietnamese history.
- Full human gold benchmark completed.
- Full source certification completed.
- API/cloud is impossible in any mode.
- Free-form demo is perfect.
- A gate result or screenshot package certifies every possible future free-form question.

## Recommended Defense Language

Use: "The system is ready for a controlled academic local demo under tested conditions."

Do not use: "The system is production-certified" or "The chatbot always answers correctly."
