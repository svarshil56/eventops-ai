# Vercel frontend and Render backend

Deploy the Next.js frontend to Vercel and deploy the FastAPI API plus the durable worker as separate Render services. This setup does not use a Render Blueprint; configure the services in their dashboards.

Removing Blueprint files from GitHub does not remove services already created in Render. If you previously created Blueprint-managed services, review and delete any you no longer want in the Render dashboard. The Render API and worker still have their own hosting costs.

## Deploy the frontend to Vercel

1. Import the GitHub repository into Vercel and set **Root Directory** to `frontend`. Vercel should detect Next.js; use `npm ci` and `npm run build`.
2. Set the frontend environment variables:
   - `SITE_URL`: the exact public frontend origin, such as `https://saarthi.example.com`.
   - `NEXT_PUBLIC_API_URL`: the public HTTPS origin of the Render API.
   - `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` and `CLERK_SECRET_KEY`: the matching Clerk keys for the Vercel environment.
   - `NEXT_PUBLIC_DEMO_MODE=false`.
3. Configure Production and Preview environments separately. Use the production domain and live Clerk keys for Production. Use a stable staging/preview origin and Clerk development keys for Preview. When `SITE_URL` is unset, the frontend falls back to Vercel's project production URL (or deployment URL) in Production and the deployment URL in Preview. Non-production Vercel deployments are automatically noindexed.
4. Redeploy after changing environment variables. `NEXT_PUBLIC_API_URL` is embedded into the frontend build.

## Deploy the backend to Render

Create two Render services from this repository, using the Docker runtime for both:

| Service | Dockerfile | Docker context | Start command | Health check |
|---|---|---|---|---|
| API web service | `backend/Dockerfile` | `backend` | `uvicorn app.main:app --host 0.0.0.0 --port $PORT --no-access-log` | `/health` |
| Background worker | `backend/Dockerfile` | `backend` | `python -m app.worker` | Not applicable |

Set `APP_ENV=staging` or `production` as appropriate. Configure only the backend's required values from `.env.production.example` in Render's Environment settings; frontend values belong in Vercel. Keep the two environments' databases, Qdrant collections/namespaces, and provider credentials separate.

- Set `DATABASE_URL` to a read-only festival database connection with TLS.
- Set `STATE_DATABASE_URL` to the separate application-owned PostgreSQL database on both API and worker.
- Set `CORS_ORIGINS` and `CLERK_AUTHORIZED_PARTIES` on the API to the exact Vercel frontend origin(s), without a path or trailing slash. The CORS origins must also be included in the authorized parties.
- Set `CLERK_ISSUER` and `CLERK_JWKS_URL` on the API for the same Clerk instance configured on Vercel.
- Keep `RAG_ADMIN_API_KEY`, `ALERT_ADMIN_API_KEY`, and `METRICS_TOKEN` on the API only. The worker does not need them.
- Set the same vector-store, embedding, and generation configuration on API and worker where required by the worker.
- Upload the approved `IFEST_2026_RAG_KNOWLEDGE_BASE.md` as a Render Secret File for the API, at the filename expected by the indexing command. Do not commit the knowledge file or credentials.

Before migrating, temporarily set `MIGRATION_DATABASE_URL` on the API only. It must use a separate migration role (`saarthi_migrator`) and target the same host, port, and database as `STATE_DATABASE_URL` (never the read-only festival `DATABASE_URL`).

### Option A — Render Free (no Shell / no one-off jobs)

Set the API service **Start Command** in Render to run migrations before `uvicorn` accepts traffic:

```sh
sh -c 'if [ -n "$MIGRATION_DATABASE_URL" ]; then python -m app.render_ops migrate --confirm-state-db saarthi_staging || exit 1; fi; exec uvicorn app.main:app --host 0.0.0.0 --port $PORT --no-access-log'
```

- While `MIGRATION_DATABASE_URL` is set, Render runs versioned, advisory-locked migrations **before** starting `uvicorn`. If migrations fail, the deploy aborts and never routes traffic.
- After verifying the migration succeeded in deploy logs, remove `MIGRATION_DATABASE_URL` from Render and redeploy so the running container has zero DDL credentials.

### Option B — Explicit Local Execution (when you hold `MIGRATION_DATABASE_URL` locally)

```sh
python -m app.render_ops migrate --confirm-state-db saarthi_staging --allow-local
```

All safety checks remain strictly enforced (`DATABASE_URL` rejection, `STATE_DATABASE_URL` match, separate migration role, advisory lock, checksum tracking, TLS required in `staging`/`production`).

### Option C — Render Paid Shell

```sh
python -m app.render_ops migrate --confirm-state-db YOUR_STATE_DATABASE_NAME
```

After confirming the migration succeeded, remove `MIGRATION_DATABASE_URL`. Once the source file and all required staging credentials are configured, index the knowledge base:

```sh
python -m app.render_ops index --confirm-namespace YOUR_STAGING_NAMESPACE
```

## Verify before routing traffic

Confirm `/ready` returns 200, the worker heartbeat is current, and Vercel sign-in works with the matching Clerk environment. Test a grounded answer, citations, an approved read-only aggregate, and an upload through the durable queue. Keep production traffic disabled until the staging checks pass.

For production, attach and verify the domain in Vercel, use live Clerk credentials, and set the Render API's `CORS_ORIGINS` and `CLERK_AUTHORIZED_PARTIES` to that exact production frontend origin. Keep database and Qdrant resources separate from staging.

## References

- [Vercel Git deployments](https://vercel.com/docs/deployments/git)
- [Vercel environment variables](https://vercel.com/docs/environment-variables)
- [Render Docker services](https://render.com/docs/docker)
- [Render background workers](https://render.com/docs/background-workers)
- [Clerk production deployment](https://clerk.com/docs/guides/development/deployment/production)
