# Motion And Accessibility Policy

## Motion

- Animate only state transitions that help orientation: new answers, citation focus and mobile source drawer opening.
- Keep interactive transitions within `160-210 ms`.
- Disable non-essential movement through `prefers-reduced-motion: reduce`.

## Accessibility

- Mode controls expose `aria-pressed` state.
- The source drawer has a close button, backdrop dismissal and Escape dismissal.
- The chat mode disclosure updates with `aria-live="polite"`.
- Text/background token pairs are chosen for readable contrast and are validated by screenshot review.
- The input and source controls stay reachable at mobile widths without horizontal overflow.

## Content Safety

- Decorative archive photography is not evidence and does not contain purported historic text.
- Sources shown beside answers continue to originate from the RAG response payload.
- Technical identifiers remain outside the primary reading experience.
