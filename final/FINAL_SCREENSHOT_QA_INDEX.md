# Final Screenshot QA Index

## Current User-Facing Captures (Stage21B)

Root:

- `data_packs/web_experience/stage21b_user_centered_visual_system_and_motion_polish/`

| Image | Viewport | Visible State |
|---|---:|---|
| `screenshots/01_home_desktop.png` | 1440 x 1024 | Reading-room opening visual, timeline and response modes |
| `screenshots/02_local_answer_sources_desktop.png` | 1440 x 1024 | Local answer with reader-facing citation excerpts |
| `screenshots/03_cloud_mode_disclosure_desktop.png` | 1440 x 1024 | AI interpretation disclosure before submission |
| `screenshots/04_home_tablet.png` | 1024 x 900 | Tablet responsive home |
| `screenshots/05_home_mobile.png` | 390 x 844 | Mobile responsive home |
| `screenshots/06_source_drawer_mobile.png` | 390 x 844 | Mobile citation drawer and backdrop |
| `screenshots/07_cloud_answer_sources_desktop.png` | 1440 x 1024 | Live AI-assisted answer with a retrieved source excerpt |

Verification:

- Local request: profile `stage20g2_candidate`, served by `persistent_service`, citation returned, cloud API/LLM/embedding calls `0 / 0 / 0`, wall latency `318.3 ms`.
- AI-assisted request: profile `stage20g2_candidate`, served by `persistent_service`, citation returned, cloud API/LLM/embedding calls `1 / 1 / 0`, wall latency `7038.9 ms`.
- Supplemental AI-assisted comparison request: 3 citations returned with cloud API/LLM/embedding calls `1 / 1 / 0`, wall latency `5489.7 ms`.
- Locally hosted fonts and decorative hero image loaded; no external browser asset requests were observed.
- No horizontal overflow was detected at checked desktop/mobile viewports; reduced-motion handling passed.
- Provider/internal connection text was not exposed in the primary reading surface.

## Prior User-Facing Captures (Stage21A)

Root:

- `data_packs/web_experience/stage21a_user_facing_redesign/`

Stage21A established the reader-facing information architecture and is retained as historical UI evidence. Stage21B supersedes it visually.

## Stage21 Local No-Cloud Captures

Root:

- `data_packs/defense/stage21_final_defense_package_and_screenshot_qa/`

The Stage21 screenshot set is retained as historical defense-package evidence. The screenshot sets are proof of selected interface states, not a universal factual-correctness guarantee.
