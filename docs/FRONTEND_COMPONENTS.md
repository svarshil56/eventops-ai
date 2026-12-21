# Frontend Components

This is a source inventory, not a list of components currently reachable through the frontend routes. The current middleware redirects `/knowledge`, `/intelligence`, `/alerts`, and `/status` to `/`; the assistant workspace is the only exposed operational UI.

- `components/layout/AppShell.tsx` — Unified sidebar, mobile drawer, header.
- `components/DemoBanner.tsx` — Explicit `DEMO ENVIRONMENT` banner.
- `components/SystemStatusPanel.tsx` — Honest 5-service status cards.
- `components/chat/ChatContainer.tsx` — Unified assistant chat with suggested prompts, clear action, context forwarding.
- `components/chat/ChatInput.tsx`, `ChatMessage.tsx`, `SourceCitation.tsx`, `AnswerCitation.tsx`, `EventFilter.tsx`, `LoadingIndicator.tsx`.
- `components/alerts/AlertsDashboard.tsx` — Active/History tabs, duplicate-action locking, feedback banners, honest empty vs. DB-unavailable states.
