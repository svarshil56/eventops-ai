# Frontend API Integration

All endpoint URLs and request timeouts (`15s` `AbortController`) are centralized in `frontend/src/lib/env.ts`.
API calls live strictly inside `frontend/src/services/`:
- `health.ts` — `fetchBackendHealth`, `fetchRagHealth`, `fetchAlertsHealth`
- `assistant.ts` — `queryAssistant`, `fetchSystemStatus`
- `rag.ts` — `searchDocuments`, `askQuestion`, `queryIntelligence`
- `alerts.ts` — `fetchActiveAlerts`, `fetchAlertHistory`, `acknowledgeAlert`, `resolveAlert`

## Missing Backend Endpoint Noted
- `GET /api/rag/documents` (listing all indexed documents with chunk counts/timestamps) does not yet exist in FastAPI, so `/knowledge` exposes semantic chunk search only and clearly states this limitation.
