# Render deployment preparation

The repository includes `render.staging.yaml` for hosted testing and `render.yaml` for production. Both define a Next.js web service, FastAPI web service and background worker. Auto-deploy is off. Review names and paid compute plans before creating a Blueprint. Render can apply configuration to existing services with matching names.

## Hosted staging on default domains

1. Push the reviewed changes to your Git repository. In Render, create a Blueprint using `render.staging.yaml`. Render assigns HTTPS `onrender.com` URLs. The frontend references the API URL automatically. Confirm the assigned frontend URL in the dashboard.
2. Set `CLERK_AUTHORIZED_PARTIES` and `CORS_ORIGINS` on the API to the exact HTTPS frontend origin. Configure the Clerk development instance with the matching test publishable key, secret key, issuer and JWKS URL. Set these in the appropriate service's Environment panel.
3. Supply separate staging PostgreSQL state and read-only festival credentials, a dedicated Qdrant collection and namespace, and a staging Gemini key and model name. Keep production resources separate. The worker references API variables through the Blueprint; sync the Blueprint after changing referenced values, and verify the worker received them. References update on Blueprint sync.
4. In the API service's Secret Files, upload the approved `IFEST_2026_RAG_KNOWLEDGE_BASE.md` under that exact filename. This file is ignored by Git. The backend image runs as a non-root user with the group needed to read Render secret files.
5. Before migrating, provide `MIGRATION_DATABASE_URL` to the API service using a temporary migration-role credential for the intended state database. The worker does not receive this credential. Use the API service shell after it starts to run the explicit initialization commands below. Replace the confirmation values with the intended staging database and namespace, then remove the temporary migration credential.

```sh
python -m app.render_ops migrate --confirm-state-db YOUR_STAGING_STATE_DB_NAME
python -m app.render_ops index --confirm-namespace YOUR_STAGING_NAMESPACE
```

6. Verify `/ready` returns 200, sign in on the hosted frontend with a test user, and ask about the festival theme and i.Relay. Check a known staging aggregate and source citations. Run authenticated load tests against staging within provider quotas. Review the worker logs and heartbeat.

The API health check uses `/health` to permit the initial migration and indexing. Keep the service out of user traffic until `/ready` and the functional checks pass. The API can be publicly reachable on its Render URL while initialization is pending.

## Production identity and domains

Render provides managed HTTPS for its default domains. Clerk production activation requires a domain you own and DNS access. A default `onrender.com` hostname does not give you control of the parent domain for Clerk's required DNS records. Use the default Render domains for development-key staging. For live Clerk keys, attach a domain you control to the frontend and complete Clerk's DNS and certificate setup. The API may retain its Render HTTPS URL.

Create a separate Blueprint from `render.yaml` only after reviewing costs, service names, credentials and the intended target resources. With a custom frontend domain, change the frontend `SITE_URL` and API authorized parties and CORS values to that exact origin. Do the same for the worker and rebuild the frontend. Supply live Clerk keys in the frontend and matching issuer and JWKS on the API. Set separate production database, Qdrant and Gemini credentials in Render's Environment panel. Keep automatic deployments off until launch approval. Perform the migration and indexing commands with production confirmations only after verifying the target and backups.

## Monitoring

The API exposes `/metrics` only with `Authorization: Bearer <METRICS_TOKEN>`. Configure the existing monitoring platform to scrape this endpoint over HTTPS using the token as a secret. Configure alerts for availability, 5xx, 429 and worker heartbeat age. A sample ruleset is in `deploy/monitoring/alerts.yml`. Also configure Render service and deployment notifications and log streaming where supported by your plan. Verify a test notification reaches the intended destination. Render ingress rejections need platform-level telemetry.

Render terminates TLS at its edge. Review trusted proxy configuration and ingress rate limiting with the hosting team before enabling public traffic. The API limiter is process-local and may see proxy addresses unless trusted forwarding is configured. The worker and API share durable state; do not scale without verifying the chosen rate-limit strategy.

## References

- [Render Blueprints](https://render.com/docs/blueprint-spec)
- [Render managed TLS](https://render.com/docs/tls)
- [Render Docker secrets](https://render.com/docs/docker-secrets)
- [Clerk production deployment](https://clerk.com/docs/guides/development/deployment/production)
