# Frontend Design Decisions

- **Restraint Over Decoration:** Deep graphite/near-black canvas (`#09090b`), hairline borders (`rgba(255,255,255,0.08)`), zero decorative gradients, and a single sky accent (`#38bdf8`) reserved for primary actions and active states.
- **Zero Extra UI Bundle Bloat:** Built minimal inline stroke SVG icons, custom `CommandPalette`, and semantic primitives directly in TypeScript + Tailwind CSS instead of pulling heavy UI libraries.
- **Typography-First Hierarchy:** Loaded **Inter** via `next/font/google` with `tabular-nums` for counts, percentages, scores, and timestamps.
- **Honest Data Only:** Every chart, bar, metric strip, and status dot reflects real backend responses or explicitly labeled `DEMO ENVIRONMENT` fixtures.
