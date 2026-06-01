# Final Web Demo Map

## Final Web Demo Path

Final web demo path is `vietnam-history-chatbot/public/` calling `/api/local-hybrid-chat` through `vietnam-history-chatbot/public/app.js`.

## Frontend Files

- `vietnam-history-chatbot/public/index.html`
- `vietnam-history-chatbot/public/app.js`
- `vietnam-history-chatbot/public/styles.css`

## Backend File

- `vietnam-history-chatbot/src/api/server.ts`

## Final Endpoints

- Chat: `POST /api/local-hybrid-chat`
- Health: `GET /api/web-demo-health`

## UI Areas

- Main chat interface: `public/index.html` and `public/app.js`
- Source/citation rendering: `public/app.js`
- Reader-facing source panel: shows clean titles and supporting excerpts without internal source identifiers.
- Technical processing details: collapsed by default and opened only on request.
- Response-mode choices: `Tra cứu` (local/no-cloud) and `Diễn giải AI` (explicit online AI generation).
- Debug panel mapping: `public/app.js`
- Styling: `public/styles.css`
- Locally served font assets: `public/assets/fonts/`
- Reader-facing archival opening visual: `public/assets/images/archive-reading-room-stage21b.png`

## Current User-Facing Redesign

Stage21B establishes the current reader-facing visual system and motion/accessibility polish while leaving the Stage20G5 runtime unchanged.

- Current UI report: `data_packs/reports/STAGE_21B_USER_CENTERED_VISUAL_SYSTEM_AND_MOTION_POLISH_REPORT.md`
- Current screenshots: `data_packs/web_experience/stage21b_user_centered_visual_system_and_motion_polish/screenshots/`
- Current design system: `final/WEB_DESIGN_SYSTEM.md`
- Default local/no-cloud profile remains `stage20g2_candidate`.

## Deprecated Web Paths / Docs

- `vietnam-history-chatbot/WEB_DEMO.md` may reference older `/api/demo-chat` behavior.
- `POST /api/demo-chat` is not the final demo endpoint.
- `POST /api/chat` is not the final demo endpoint.
