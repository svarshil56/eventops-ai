# Frontend Architecture

Next.js 15 (App Router) + TypeScript + Tailwind CSS 4.

## Routes
| Route | Rendering | Backend Integration |
|---|---|---|
| `/` | Dynamic Server Component | `/health`, `/api/system/status`, `/api/alerts/health`, `/api/rag/health` |
| `/chat` | Client (`ChatContainer`) | `POST /api/assistant/query` |
| `/knowledge` | Client | `POST /api/rag/search` |
| `/intelligence` | Client | `POST /api/intelligence/query` |
| `/alerts` | Client (`AlertsDashboard`) | `/api/alerts/{active,history}`, `PATCH /{id}/{acknowledge,resolve}` |
| `/status` | Dynamic Server Component | `/health`, `/api/system/status`, `/api/rag/health`, `/api/alerts/health` |

## Shared Shell
`AppShell` provides the persistent desktop sidebar, responsive mobile drawer, sticky header, and active-route indication across all 6 pages. `DemoBanner` renders conditionally when `NEXT_PUBLIC_DEMO_MODE=true`.
