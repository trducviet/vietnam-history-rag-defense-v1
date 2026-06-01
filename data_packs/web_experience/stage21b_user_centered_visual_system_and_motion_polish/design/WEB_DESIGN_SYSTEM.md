# Sử Việt - User-Centered Visual System

## Goal

Turn the web interface into a calm digital reading room for people exploring Vietnamese history, while retaining direct access to sources and keeping technical evidence secondary.

## Product Experience

- Primary activity: ask a historical question and read an answer with supporting excerpts.
- Primary audience: students, reviewers and curious readers who need clarity before technical detail.
- Tone: scholarly, approachable, restrained and source-conscious.
- Interface hierarchy: question -> answer -> citation excerpt -> optional technical disclosure.

## Visual Direction

The interface uses an archival reading-room metaphor without presenting decorative imagery as historical evidence. The opening state is a documentary still-life with negative space for concise copy; after a question is sent, the answer becomes the visual focus.

### Color Tokens

| Token | Value | Use |
|---|---|---|
| `paper` | `#F6F3EC` | library/navigation background |
| `surface` | `#FFFEFA` | reading surface |
| `ink` | `#17242D` | primary text |
| `muted` | `#66747D` | secondary text |
| `heritage` | `#91362F` | primary action and historical year emphasis |
| `jade` | `#22554A` | grounded/local state |
| `citation` | `#276487` | clickable citations and sources |
| `gold` | `#B78738` | restrained archival accent |

### Typography

- Interface/body: `Be Vietnam Pro`, locally hosted WOFF2, weights 400/500/600/700.
- Headings/brand: `Literata`, locally hosted WOFF2, weights 600/700.
- Both families include Vietnamese subsets and local license files.
- Runtime does not fetch font resources from external CDNs.

### Spacing And Shape

- Radius is capped at `8px`; repeated source/suggestion items are the only card-like containers.
- Navigation is low contrast until hovered; the question and answer remain dominant.
- Source excerpts use a gold rule to distinguish evidence from generated wording.

## Interaction Rules

- Two modes are visible in user language: `Tra cứu` and `Diễn giải AI`.
- Switching to AI mode updates disclosure copy before the user sends a question.
- Citations open or focus the matching excerpt; the mobile source drawer uses a dismissible backdrop and Escape handling.
- Technical processing is collapsed by default and remains accessible on demand.

## Motion Policy

- Motion intensity is intentionally low: `160-210ms` for button, drawer, message and source focus transitions.
- Movement communicates state change only: message arrival, source focus and drawer opening.
- The stylesheet implements `prefers-reduced-motion: reduce` with effectively disabled transitions and animations.
- No WebGPU scene or long decorative animation is used in the core research flow.

## Responsive Policy

- Desktop: discovery navigation, reading column and citations are simultaneously visible.
- Tablet: citations become a drawer to protect answer width.
- Mobile: discovery is compact, prompt remains reachable, citations are opened explicitly.
- Required QA viewports: `1440x1024`, `1024x900`, and `390x844`.

## Source-Informed Decisions

| Reference | Adopted Principle |
|---|---|
| Impeccable | Audit typography, spacing, hierarchy, contrast and polish as a repeatable quality pass. |
| Awesome Design / Stitch concepts | Keep a durable written design specification before further UI variation. |
| Taste Skill / UI UX Pro Max concepts | Make visual density, palette and interaction choices deliberate rather than template-driven. |
| Google Fonts | Use Vietnamese-capable families, saved locally for runtime stability. |
| Playwright testing principles | Cover responsive visual states and interaction behavior through repeatable browser capture. |
| GSAP / WebGPU references | Defer high-motion or 3D work; it is not appropriate for the reading-first task. |

## Claim Boundary

This stage changes presentation and interaction only. It does not change the Stage20G5 runtime profile, retrieval, answer templates, corpus, indexes, or factual-quality claim.
