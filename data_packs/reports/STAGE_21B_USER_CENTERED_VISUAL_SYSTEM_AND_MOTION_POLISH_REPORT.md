# Stage21B User-Centered Visual System And Motion Polish Report

## Executive Summary

- Status: `21B_USER_CENTERED_VISUAL_SYSTEM_PASSED_READY_FOR_DUAL_MODE_DEMO`
- Current web URL: `http://localhost:3000/`
- Result: the public interface presents `Sử Việt` as a reading-first historical inquiry product with self-hosted Vietnamese typography, a restrained archival opening visual, readable citation excerpts, responsive source access and reduced-motion handling.
- Runtime boundary: preserved. No server, corpus, index, retrieval or answer-template changes were made.
- Local smoke: HTTP `200`, profile `stage20g2_candidate`, `persistent_service`, 1 citation, `318.3 ms`, cloud API/LLM/embedding calls `0 / 0 / 0`.
- AI-assisted smoke after enabling 9Router: HTTP `200`, profile `stage20g2_candidate`, `persistent_service`, 1 citation, `7038.9 ms`, explicit cloud API/LLM/embedding calls `1 / 1 / 0`.
- Supplemental AI-assisted comparison smoke: HTTP `200`, 3 citations, `5489.7 ms`, explicit cloud API/LLM/embedding calls `1 / 1 / 0`.

## Design Direction

The interface is designed as a digital archival reading room, not a technical test dashboard. The opening state uses a local decorative archive photograph with concise copy focused on Vietnamese history from 1930 to 1975. Answers and their source excerpts become the reading focus after the first question.

Design specification:

- `data_packs/web_experience/stage21b_user_centered_visual_system_and_motion_polish/design/WEB_DESIGN_SYSTEM.md`
- `final/WEB_DESIGN_SYSTEM.md`

## Changes Implemented

Frontend files modified:

- `vietnam-history-chatbot/public/index.html`
- `vietnam-history-chatbot/public/styles.css`
- `vietnam-history-chatbot/public/app.js`

Local assets added:

- `vietnam-history-chatbot/public/assets/fonts/`: locally hosted `Be Vietnam Pro` and `Literata` WOFF2 subsets plus licenses.
- `vietnam-history-chatbot/public/assets/images/archive-reading-room-stage21b.png`: decorative opening visual; not a historical source.

Interaction improvements:

- Reader-facing mode labels: `Tra cứu` and `Diễn giải AI`.
- The AI-assisted mode discloses online interpretation from retrieved sources before use.
- Mobile citations open in a dismissible drawer with backdrop and Escape support.
- Provider-unavailable output, when encountered, is rewritten at the presentation layer into user-facing language; technical provider wording is not shown in the answer area.
- Motion is restrained and fully reduced under `prefers-reduced-motion`.

## QA Evidence

Screenshots:

| Screenshot | Viewport | State |
|---|---:|---|
| `01_home_desktop.png` | 1440 x 1024 | Opening reading-room visual and exploration prompts |
| `02_local_answer_sources_desktop.png` | 1440 x 1024 | Local answer with cited excerpts |
| `03_cloud_mode_disclosure_desktop.png` | 1440 x 1024 | AI mode disclosure before submission |
| `04_home_tablet.png` | 1024 x 900 | Responsive tablet layout |
| `05_home_mobile.png` | 390 x 844 | Responsive mobile opening layout |
| `06_source_drawer_mobile.png` | 390 x 844 | Mobile citations drawer |
| `07_cloud_answer_sources_desktop.png` | 1440 x 1024 | Live AI-assisted answer with retrieved source excerpt |

Automated observations:

- Hero image loaded from a local path: yes.
- Self-hosted body and heading fonts loaded: yes.
- External asset requests while loading UI: `0`.
- Desktop/mobile horizontal overflow: none detected.
- Technical disclosure closed by default: yes.
- Internal Stage/gate/provider terminology in the primary home view: none detected.
- Reduced-motion override applied: yes.
- Live AI-assisted answer displayed without exposing provider/internal connection text in the reading surface: yes.

Evidence files:

- `data_packs/web_experience/stage21b_user_centered_visual_system_and_motion_polish/qa/ui_qa_summary.json`
- `data_packs/web_experience/stage21b_user_centered_visual_system_and_motion_polish/qa/cloud_live_supplemental_smoke.json`
- `data_packs/web_experience/stage21b_user_centered_visual_system_and_motion_polish/screenshots/screenshot_inventory.json`

## Runtime And Governance Boundary

- Final local endpoint remains `POST /api/local-hybrid-chat`.
- Optional AI-assisted endpoint remains `POST /api/9router-fast-chat`.
- Default promoted data profile remains `stage20g2_candidate`.
- No corpus, source, embedding cache or FAISS index was modified.
- Local smoke produced zero cloud calls and remains the no-cloud proof path.
- AI-assisted mode successfully invoked cloud generation after the user enabled 9Router; it is explicitly not no-cloud.
- Cloud embedding calls remained `0`; the validated AI-assisted requests use local retrieval plus online final wording.
- Frontend runtime loads no external font or image asset.

## Reference Basis

The visual decisions follow the requested design references, used as guidance rather than installed runtime dependencies:

- [Impeccable](https://github.com/pbakaus/impeccable)
- [Awesome Design MD](https://github.com/VoltAgent/awesome-design-md)
- [UI UX Pro Max Skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill)
- [Taste Skill](https://github.com/Leonxlnx/taste-skill)
- [Google Fonts](https://fonts.google.com/)
- [Playwright](https://github.com/microsoft/playwright)
- [GSAP Skills](https://github.com/greensock/gsap-skills)
- [WebGPU Skill](https://github.com/dgreenheck/webgpu-claude-skill)

## Remaining Limitation

`Diễn giải AI` currently takes several seconds per live request because final wording is generated online. It should be presented as the more natural optional wording path, not the low-latency or no-cloud path.

## Decision

`21B_USER_CENTERED_VISUAL_SYSTEM_PASSED_READY_FOR_DUAL_MODE_DEMO`

The website upgrade and both user-visible modes are verified under the current running services. Use `Tra cứu` for no-cloud defense claims and label `Diễn giải AI` as online assistance.
