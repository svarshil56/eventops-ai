# i.FEST SAARTHI Frontend

Next.js 15 App Router frontend built with TypeScript, Tailwind CSS, and Clerk integration.

## Routes

| Route | Purpose |
|---|---|
| `/` | Public i.FEST SAARTHI landing page |
| `/overview` | Redirects to the festival dashboard |
| `/chat` | i.FEST SAARTHI festival assistant |
| `/knowledge`, `/intelligence`, `/alerts`, `/status` | Redirect to the festival dashboard |
| `/sign-in`, `/sign-up` | Clerk authentication pages when configured |

The dashboard uses the official i.FEST About page and the official 2026 teaser. Update `src/components/FestivalDashboard.tsx` when the next edition is announced.

## Local development

```powershell
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_URL` to a browser-reachable backend URL. Clerk UI protection is enabled when `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` is configured, except in explicit demo mode. Configure the backend Clerk settings as well to protect API routes.

In production and staging, operational API routes require a verified administrator role of `admin` or `org:admin` in the Clerk token. Configure the role claim in Clerk before granting operator access.

## Production and search indexing

Set `SITE_URL` to the final public HTTPS origin before running `npm run build`. The landing page is indexable only in a production build with a valid HTTPS site origin. Without one, the site emits noindex and blocks crawlers. Workspace routes remain noindex and are excluded from the sitemap.

Set `NEXT_PUBLIC_API_URL` to the public HTTPS API origin and configure production Clerk keys for the frontend. Configure `APP_ENV=production`, `CLERK_AUTH_ENABLED=true`, `CLERK_JWKS_URL`, `CLERK_ISSUER`, `CLERK_AUTHORIZED_PARTIES`, and the allowed CORS origins on the backend. Keep demo mode disabled on both services. Production workspace access fails closed when authentication is unconfigured.

After deployment, check `/`, `/robots.txt`, and `/sitemap.xml` on the public domain. Submit the sitemap in Google Search Console after verifying the domain. Configure HTTPS and environment secrets in your hosting platform. Rebuild after changing public environment variables or the site origin. For the Vercel frontend and Render backend setup, follow [the deployment guide](../docs/VERCEL_RENDER_DEPLOYMENT.md).

## Scripts

- `npm run dev` — Start the development server.
- `npm run build` — Create a production build.
- `npm run start` — Serve a production build.
- `npm run lint` — Run ESLint.
- `npm run typecheck` — Run `tsc --noEmit`.

These are available validation commands, not a claim that the current worktree has passed them; see the repository CI workflow for the latest results.
