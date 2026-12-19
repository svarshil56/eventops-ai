# EventOps AI — Frontend

Next.js (App Router) + TypeScript + Tailwind CSS frontend for EventOps AI.

## Phase 0 Scope

- Clean App Router layout and starter status dashboard page (`src/app/page.tsx`)
- Typed API service client for the backend health endpoint (`src/services/health.ts`)
- Environment configuration helper (`src/lib/env.ts`)
- Shared health response types (`src/types/health.ts`)

## Planned Features (Added Incrementally in Phase 7)

- Document-grounded RAG chat interface with inline source citations
- Live database metrics view separated clearly from document-derived answers
- Proactive registration capacity alerts panel

## Local Setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

## Scripts

- `npm run dev` — Start development server
- `npm run build` — Production build check
- `npm run lint` — ESLint check
- `npm run typecheck` — TypeScript type check
