# i.FEST SAARTHI — Design System

## Design Philosophy
Inspired by Apple, Linear, Raycast, and Stripe: quiet precision, strong typography, hairline borders, generous whitespace, and purposeful motion that respects `prefers-reduced-motion`.

## Tokens (`frontend/src/app/globals.css`)
- **Canvas:** `--bg-canvas` (`#09090b`)
- **Sidebar:** `--bg-sidebar` (`#0d0d10`)
- **Surface:** `--bg-surface` (`#111115`)
- **Elevated:** `--bg-elevated` (`#17171c`)
- **Hairline Borders:** `--border-subtle` (`rgba(255,255,255,0.08)`), `--border-strong` (`rgba(255,255,255,0.14)`)
- **Accent:** `--accent` (`#38bdf8`) used strictly for active states and primary actions
- **Typography:** Inter via `next/font/google` with `tabular-nums` for all metrics, scores, and timestamps
- **Motion:** `--motion-fast` (`160ms`), `--motion-base` (`240ms`), `animate-fade-in-up`, global reduced-motion override

## Primitives (`frontend/src/components/ui/`)
- `Badge.tsx` — semantic pill indicators (`neutral`, `info`, `success`, `warning`, `danger`)
- `Button.tsx` — tactile `primary`, `secondary`, `ghost` controls
- `EmptyState.tsx` — calm empty/unavailable views
- `Icons.tsx` — minimal inline stroke SVG icons (zero icon-bundle bloat)
- `CommandPalette.tsx` — `⌘K` / `Ctrl+K` keyboard navigation modal
