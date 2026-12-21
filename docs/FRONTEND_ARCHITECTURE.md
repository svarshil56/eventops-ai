# Frontend Architecture

Next.js 15 App Router, TypeScript, and Tailwind CSS 4.

## Routes exposed by the current middleware

| Route | Current behavior | Backend integration |
|---|---|---|
| `/` | Public i.FEST landing/dashboard | No operational API call is required to render the landing page. |
| `/chat` | SAARTHI assistant workspace | `POST /api/assistant/query` |
| `/overview` | Redirects to `/` | None |
| `/knowledge`, `/intelligence`, `/alerts`, `/status` | Redirect to `/` in middleware | Their page components and API clients remain in source, but are not exposed through these routes. |
| `/sign-in`, `/sign-up` | Clerk pages when configured | Clerk authentication |

When Clerk is configured, `/chat` is protected. In local development with Clerk unconfigured, it is available without a token; deployed production without authentication configuration fails closed. Middleware redirects the internal legacy routes regardless of Clerk configuration.

## Shared shell

`AppShell` is used by the assistant workspace and includes the two current navigation destinations (`/` and `/chat`). Legacy knowledge, intelligence, alerts, and status components remain in the repository but are not reachable from the current navigation. `DemoBanner` is conditional on `NEXT_PUBLIC_DEMO_MODE=true`.
